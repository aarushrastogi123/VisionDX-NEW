# VisionDX | Designed and developed by Aarush Rastogi | Copyright (c) 2026 Aarush Rastogi
import hashlib
import json
import subprocess
from pathlib import Path


def digest(path):
    data = path.read_bytes()
    if path.suffix.lower() not in {".pth", ".png", ".jpg", ".svgz", ".ico"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


if __name__ == "__main__":
    manifest = Path("provenance/2026-12-18.json")
    raw = manifest.read_bytes()
    subprocess.run([
        "ssh-keygen", "-Y", "verify", "-f", "provenance/allowed_signers",
        "-I", "aarushrastogi123", "-n", "visiondx", "-s", str(manifest) + ".sig",
    ], input=raw, check=True)
    files = json.loads(raw)["sha256"]
    changed = [name for name, expected in files.items()
               if not Path(name).is_file() or digest(Path(name)) != expected]
    if changed:
        raise SystemExit("Changed or missing files\n" + "\n".join(changed))
    print(f"Verified {len(files)} files")
