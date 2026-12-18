# VisionDX local inference

Run one backend process. From this directory, activate the Python environment,
install requirements and run `python app.py`. It listens on 127.0.0.1:8001.
Use `GET /health` for readiness. Start Next.js with `npm run dev` in the parent
directory. Use localhost or 127.0.0.1 on port 4317.

Both processes read INFERENCE_SECRET from the parent .env.local file. Use one
line with 64 random lowercase hexadecimal characters after the equals sign,
without quotes. Generate it once as shown in the root README. If .env.local
already exists, preserve its other values. Never commit or expose the secret
in a NEXT_PUBLIC variable. Restart both processes after rotation.

## Vercel production

Keep INFERENCE_SECRET local. Vercel generates a separate Ed25519 key during
each production build. Only the ticket function needs the private key. Never
distribute build artifacts or commit .visiondx-signing.pem. The backend reads
the public key over HTTPS from https://visiondx.vercel.app/api/upload-ticket
and caches it for 30 seconds. Retry after that interval following a redeploy.
Set NEXT_PUBLIC_API_URL to your reserved HTTPS ngrok endpoint and redeploy.
Start ngrok with `ngrok http http://127.0.0.1:8001 --url=YOUR_HTTPS_URL --inspect=false`.
Stop the tunnel when the demo is offline. Local development does not require it.

The frontend hashes the selected image and requests a 90-second upload ticket
from POST /api/upload-ticket. It sends the original PNG or JPEG body directly
to POST /predict with a bearer ticket. Maximum size is 16 MiB and 25 megapixels.
The model server verifies origin, signature, expiry, nonce and file hash. It
remembers used tickets in memory until expiry or restart and limits outstanding
used tickets to 60. Keep one worker. Guests can request tickets. Browser origin
checks cannot authenticate a person or prevent scripts from imitating a browser.
Use private access controls before handling sensitive data.

Run `node test-upload.mjs http://localhost:4317 http://127.0.0.1:8001` for
synthetic inference and access checks. For production pass the deployed frontend
and the HTTPS tunnel URL as the two arguments.
