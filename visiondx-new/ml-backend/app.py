# VisionDX | Designed and developed by Aarush Rastogi | Copyright (c) 2026 Aarush Rastogi
import hashlib
import asyncio
from io import BytesIO
from urllib.request import urlopen
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from starlette.concurrency import run_in_threadpool
import re
import time
import os
from pathlib import Path

import torch
import torch.nn as nn

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from fastapi.responses import JSONResponse
from PIL import Image, UnidentifiedImageError

from torchvision import models, transforms


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = (
    BASE_DIR /
    "models" /
    "visiondx_resnet50_best.pth"
)


# ============================================================
# DEVICE
# ============================================================

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
ORIGINS = (
    "http://localhost:4317",
    "http://127.0.0.1:4317",
    "https://visiondx.vercel.app",
)
MAX_BYTES = 16 * 1024 * 1024
used = {}


def load_key():
    key = os.getenv("INFERENCE_SECRET")
    local = BASE_DIR.parent / ".env.local"
    if not key and local.is_file():
        key = next((line.split("=", 1)[1] for line in local.read_text().splitlines()
                    if line.startswith("INFERENCE_SECRET=")), None)
    if not key or not re.fullmatch("[0-9a-f]{64}", key):
        raise RuntimeError("Set a 32-byte hex INFERENCE_SECRET")
    return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(key)).public_key()


KEY = load_key()
PRODUCTION = "https://visiondx.vercel.app"
key_lock = asyncio.Lock()
cached_key = None
refresh_at = 0


def fetch_key():
    url = PRODUCTION + "/api/upload-ticket"
    with urlopen(url, timeout=5) as response:
        if response.geturl() != url:
            raise ValueError("Unexpected key location")
        key = load_pem_public_key(response.read(256))
        if not isinstance(key, Ed25519PublicKey):
            raise ValueError("Unexpected key type")
        return key


async def production_key():
    global cached_key, refresh_at
    async with key_lock:
        if time.monotonic() >= refresh_at:
            cached_key = None
            refresh_at = time.monotonic() + 5
            cached_key = await run_in_threadpool(fetch_key)
            refresh_at = time.monotonic() + 30
        if cached_key is None:
            raise ValueError("Signing key unavailable")
        return cached_key


@app.middleware("http")
async def authorize(request: Request, call_next):
    # Check before reading the body. Uvicorn runs a single worker.
    origin = request.headers.get("origin")
    if origin is not None and origin not in ORIGINS:
        return JSONResponse({"detail": "Origin denied."}, 403)
    if request.url.path == "/predict" and request.method == "POST":
        if origin not in ORIGINS:
            return JSONResponse({"detail": "Missing origin."}, 403)
        auth = request.headers.get("authorization", "")
        match = re.fullmatch(r"Bearer ([0-9]{10})[.]([a-f0-9]{32})[.]([a-f0-9]{64})[.]([a-f0-9]{128})", auth)
        if not match:
            return JSONResponse({"detail": "Upload authorization required."}, 401)
        expiry, nonce, digest, signature = match.groups()
        now = int(time.time())
        payload = f"{origin}.{expiry}.{nonce}.{digest}".encode()
        try:
            key = await production_key() if origin == PRODUCTION else KEY
            key.verify(bytes.fromhex(signature), payload)
        except (OSError, ValueError):
            return JSONResponse({"detail": "Authorization unavailable."}, 503)
        except InvalidSignature:
            return JSONResponse({"detail": "Invalid upload."}, 401)
        if not now < int(expiry) <= now + 120:
            return JSONResponse({"detail": "Invalid or expired upload."}, 401)
        for item in list(used):
            if used[item] <= now:
                del used[item]
        if nonce in used:
            return JSONResponse({"detail": "Upload already used."}, 401)
        if len(used) >= 60:
            return JSONResponse({"detail": "Too many uploads. Try again later."}, 429)
        length = request.headers.get("content-length", "")
        if not re.fullmatch("[0-9]{1,8}", length) or not 0 < int(length) <= MAX_BYTES:
            return JSONResponse({"detail": "Choose an image up to 16 MiB."}, 413)
        used[nonce] = int(expiry)
        request.state.digest = digest
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "ngrok-skip-browser-warning"],
)


# IMAGE TRANSFORM
# Must match validation/testing transform
# ============================================================

transform = transforms.Compose([
    transforms.Resize((224, 224)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# ============================================================
# LOAD MODEL
# ============================================================

print("=" * 60)
print("Loading VisionDX Model")
print("=" * 60)

print(f"Device: {device}")
print(f"Model path: {MODEL_PATH}")


if not MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Model not found at: {MODEL_PATH}"
    )


checkpoint = torch.load(
    MODEL_PATH,
    map_location=device,
    weights_only=True
)


class_names = checkpoint["class_names"]
num_classes = checkpoint["num_classes"]


print("\nClasses:")

for index, class_name in enumerate(class_names):
    print(f"{index}: {class_name}")


# Create the same ResNet50 architecture

model = models.resnet50(
    weights=None
)


# Must exactly match train.py

model.fc = nn.Sequential(
    nn.Dropout(0.3),
    nn.Linear(
        model.fc.in_features,
        num_classes
    )
)


# Load trained weights

model.load_state_dict(
    checkpoint["model_state_dict"]
)


model = model.to(device)

model.eval()


print("\n[OK] VisionDX model loaded successfully!")
print("=" * 60)


# ============================================================
@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/predict")
async def predict(request: Request):
    if request.headers.get("content-type") not in ("image/png", "image/jpeg", "image/jpg"):
        raise HTTPException(415, "Choose a PNG or JPEG image.")
    data = await request.body()
    if hashlib.sha256(data).hexdigest() != request.state.digest:
        raise HTTPException(400, "Image does not match upload authorization.")
    return await run_in_threadpool(classify, data)


def classify(data):
    try:
        with Image.open(BytesIO(data), formats=["JPEG", "PNG"]) as source:
            if source.width * source.height > 25_000_000:
                raise HTTPException(413, "Image exceeds 25 megapixels.")
            image = source.convert("RGB")
    except (OSError, ValueError, Image.DecompressionBombError, UnidentifiedImageError):
        raise HTTPException(400, "Invalid image.") from None

    try:
        image_tensor = transform(
            image
        )


        image_tensor = (
            image_tensor
            .unsqueeze(0)
            .to(device)
        )


        # ----------------------------------------------------
        # Model prediction
        # ----------------------------------------------------

        with torch.no_grad():

            outputs = model(
                image_tensor
            )


            probabilities = torch.softmax(
                outputs,
                dim=1
            )[0]


            confidence, predicted_index = (
                torch.max(
                    probabilities,
                    dim=0
                )
            )


        predicted_index = (
            predicted_index.item()
        )


        confidence = (
            confidence.item() * 100
        )


        predicted_class = (
            class_names[predicted_index]
        )


        # ----------------------------------------------------
        # All class probabilities
        # ----------------------------------------------------

        all_predictions = {}


        for index, class_name in enumerate(
            class_names
        ):

            all_predictions[class_name] = round(
                probabilities[index].item() * 100,
                2
            )


        # ----------------------------------------------------
        # Return result
        # ----------------------------------------------------

        return {

            "prediction": predicted_class,

            "confidence": round(
                confidence,
                2
            ),

            "all_predictions": all_predictions

        }


    except RuntimeError:
        raise HTTPException(500, "Error processing image.") from None


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001, limit_concurrency=8, proxy_headers=False)
