/* VisionDX | Designed and developed by Aarush Rastogi | Copyright (c) 2026 Aarush Rastogi */
import type { NextConfig } from "next";
import { generateKeyPairSync } from "node:crypto";
import { writeFileSync } from "node:fs";
import { PHASE_PRODUCTION_BUILD } from "next/constants";

const nextConfig: NextConfig = {
  outputFileTracingIncludes: {
    "/api/upload-ticket": ["./.visiondx-signing.pem"],
  },
  // Keep the 4317 dev server's build state separate from a pre-existing server.
  distDir: process.env.NODE_ENV === "development" ? ".next-dev-4317" : ".next",
};

export default function config(phase: string) {
  if (phase === PHASE_PRODUCTION_BUILD && process.env.VERCEL === "1") {
    const { privateKey } = generateKeyPairSync("ed25519");
    writeFileSync(".visiondx-signing.pem", privateKey.export({
      format: "pem", type: "pkcs8",
    }), { mode: 0o600 });
  }
  return nextConfig;
}
