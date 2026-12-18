/* VisionDX | Designed and developed by Aarush Rastogi | Copyright (c) 2026 Aarush Rastogi */
import { createPrivateKey, createPublicKey, randomBytes, sign } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";

function signingKey() {
  if (process.env.VERCEL === "1") {
    return createPrivateKey(readFileSync(join(process.cwd(), ".visiondx-signing.pem")));
  }
  const seed = process.env.INFERENCE_SECRET;
  if (!seed || !/^[a-f0-9]{64}$/.test(seed)) throw new Error("Missing local signing key");
  // RFC 8410 PKCS#8 encoding of a 32-byte Ed25519 private seed.
  return createPrivateKey({
    format: "der", type: "pkcs8",
    key: Buffer.from("302e020100300506032b657004220420" + seed, "hex"),
  });
}

export function GET() {
  const key = createPublicKey(signingKey()).export({ format: "pem", type: "spki" });
  return new Response(key, { headers: { "Cache-Control": "no-store" } });
}

export async function POST(request: Request) {
  const origin = request.headers.get("origin");
  const allowed = process.env.VERCEL === "1"
    ? ["https://visiondx.vercel.app"]
    : ["http://localhost:4317", "http://127.0.0.1:4317"];
  if (!origin || !allowed.includes(origin) ||
      new URL(origin).host !== request.headers.get("host") ||
      request.headers.get("sec-fetch-site") !== "same-origin") {
    return new Response(null, { status: 403 });
  }
  const digest = request.headers.get("x-image-sha256") ?? "";
  if (!/^[a-f0-9]{64}$/.test(digest)) {
    return new Response(null, { status: 400 });
  }
  const nonce = randomBytes(16).toString("hex");
  const payload = `${Math.floor(Date.now() / 1000) + 90}.${nonce}.${digest}`;
  const signature = sign(null, Buffer.from(`${origin}.${payload}`), signingKey());
  return Response.json({ token: `${payload}.${signature.toString("hex")}` }, {
    headers: { "Cache-Control": "no-store" },
  });
}
