import assert from "node:assert/strict";
import { createHash } from "node:crypto";

// Synthetic one-pixel PNG. Run with both the frontend and backend started.
const image = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=", "base64");
const [origin, api] = process.argv.slice(2);
const url = api + "/predict";
const headers = { origin, "ngrok-skip-browser-warning": "true" };

async function check(path, status, method, fields, body) {
  const res = await fetch(path, { method, headers: fields, body, redirect: "error" });
  assert.equal(res.status, status, method + " " + path + " returned " + res.status);
  if (path === url && status === 200) {
    assert.equal(res.headers.get("access-control-allow-origin"), origin);
  }
  return res;
}

for (const path of ["/", "/docs", "/redoc", "/openapi.json"]) {
  await check(api + path, 404, "GET", headers);
}
const cors = { origin, "Access-Control-Request-Method": "POST",
  "Access-Control-Request-Headers": "authorization,content-type,ngrok-skip-browser-warning" };
await check(url, 200, "OPTIONS", cors);
for (const other of ["https://visiondx-preview.vercel.app", "http://localhost:3000"]) {
  await check(url, 400, "OPTIONS", { ...cors, origin: other });
}
await check(url, 401, "POST", headers, image);
await check(url, 403, "POST", { ...headers, origin: "https://example.org" }, image);
const ticket = origin + "/api/upload-ticket";
const request = { origin, "Sec-Fetch-Site": "same-origin",
  "x-image-sha256": createHash("sha256").update(image).digest("hex") };
await check(ticket, 403, "POST", { ...request, "Sec-Fetch-Site": "cross-site" });
async function authorize() {
  const res = await check(ticket, 200, "POST", request);
  const { token } = await res.json();
  return { ...headers, "Content-Type": "image/png", Authorization: "Bearer " + token };
}
await check(url, 400, "POST", await authorize(), Buffer.from("altered"));
const auth = await authorize();
const res = await check(url, 200, "POST", auth, image);
const result = await res.json();
assert.equal(Object.keys(result.all_predictions).length, 7);
assert.ok(result.prediction in result.all_predictions);
await check(url, 401, "POST", auth, image);
console.log(origin, "passed");
