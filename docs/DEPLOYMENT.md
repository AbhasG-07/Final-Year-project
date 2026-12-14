# Deployment, mobile access, and QR

## Short answer

- **Vercel alone is not a good fit for this repository as-is.** It is a serverless platform; this app
  needs a long-running FastAPI process, local image storage, SQLite, background pipeline state, and
  WeasyPrint's native libraries.
- **Use a container host with a persistent disk** — Render, Railway, Fly.io, or a small VPS — and put
  the built React app behind the same FastAPI origin.
- **Mobile works** through the responsive UI. Scan the QR on the System page (or a printed slide) to
  open the deployed HTTPS URL. Uploads and PDF downloads work in a mobile browser.
- **For a local phone demo**, bind the backend to `0.0.0.0`, use the laptop's LAN IP, and generate the
  QR for `http://192.168.x.x:8000`. No camera API is used, so HTTP is sufficient.

---

## Why not Vercel as-is?

| Requirement | Vercel serverless | This app |
|---|---|---|
| Long-running process | Functions are short-lived | Pipeline stages + report generation can take 30–90 s |
| Filesystem | Read-only except `/tmp`, ephemeral | Uploads and thumbnails persisted under `backend/data/uploads` |
| Database | No bundled SQLite persistence | SQLite + local files |
| Native libs | Limited | WeasyPrint needs Pango/Cairo/HarfBuzz |
| Background work | Not durable | Stage state and retries are persisted |
| Large multipart uploads | Request-size/time limits | Up to 12 images × 15 MB |

You *could* port it to Vercel with Postgres, S3/R2, a queue, and an external PDF renderer, but that is
a different architecture and not necessary for a demonstration.

The frontend alone can be hosted on Vercel, but the API still needs a container host; that adds CORS
and two deployments for no benefit here.

---

## Option A — Render (recommended for a quick public demo)

1. Push this repository to GitHub.
2. In Render, **New → Web Service**, connect the repo.
3. Runtime: **Docker**. Render detects the root `Dockerfile`.
4. Add environment variables:
   - `FABRICSPEC_PROVIDER=opencode-go`
   - `FABRICSPEC_MODEL=gemini-4-argon`
   - `FABRICSPEC_OPENCODE_API_KEY=oc_sk_...`
   - `FABRICSPEC_REPORT_LLM_ENABLED=true`
   - `FABRICSPEC_DATA_DIR=/data`
5. Add a **persistent disk** mounted at `/data` (paid instance; the free tier's disk is ephemeral).
6. Health check path: `/api/health`.
7. Deploy, open the HTTPS URL, go to **System**, enter that URL in the QR card, download the QR for
   your slide.

Without a persistent disk, the demo still runs, but uploads/history disappear on redeploy.

## Option B — Railway

1. **New Project → Deploy from GitHub repo.**
2. Railway builds the `Dockerfile`.
3. Add a **Volume** mounted at `/data`.
4. Add the same environment variables as above.
5. Generate a public domain, then use it in the System QR card.

## Option C — Fly.io

```bash
fly launch --no-deploy          # accept the Dockerfile
fly volumes create fabricspec_data --size 1
fly secrets set \
  FABRICSPEC_PROVIDER=opencode-go \
  FABRICSPEC_MODEL=gemini-4-argon \
  FABRICSPEC_OPENCODE_API_KEY=oc_sk_... \
  FABRICSPEC_REPORT_LLM_ENABLED=true \
  FABRICSPEC_DATA_DIR=/data
# add a [mounts] entry: source = "fabricspec_data", destination = "/data"
fly deploy
```

## Option D — Small VPS (most control)

```bash
git clone https://github.com/AbhasG-07/Final-Year-project.git
cd Final-Year-project
cp .env.example .env
# edit .env with the key and model
docker compose up -d --build
```

Then put Caddy or Nginx in front for HTTPS:

```caddyfile
fabricspec.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

Caddy obtains a certificate automatically. Open ports 80/443 only; do not expose 8000 publicly.

---

## QR code

The backend generates QR PNGs locally:

```
GET /api/qr?url=https://fabricspec.example.com
```

The **System** page has a “Open on a phone / judge QR” card where you can edit the public URL, copy
it, and download `fabricspec-qr.png`. Put that PNG on a slide; judges scan it and land on the live app.

The URL is only encoded into a QR — the backend does not fetch it. Only absolute `http(s)` URLs up to
500 characters are accepted.

---

## Mobile behaviour

- The layout has a desktop sidebar and a mobile drawer; pages stack to one column.
- File inputs accept JPEG/PNG/WebP. On iOS, Safari may offer the photo library or camera.
- The PDF download uses a normal browser download; the JSON export is also downloadable.
- A 6-image sample analysis is realistic on a phone; 12 images on a slow connection may take longer.
- If you need a true in-browser camera capture (not just the file picker), add a `getUserMedia` flow.
  That requires HTTPS; the current upload flow does not.

### Local LAN demo

```bash
cd backend
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
hostname -I     # e.g. 192.168.1.42
```

Build the frontend first (`cd frontend && npm run build`) so FastAPI serves it. On the phone, open
`http://192.168.1.42:8000`, or generate a QR for that URL in System. Ensure the laptop firewall allows
port 8000 on the local network.

---

## Security and data notes

This is a **single-user demonstration**, not a multi-tenant service.

- There is no authentication or user isolation. Anyone with the URL can see all analyses and uploads.
- Uploaded images may be client-confidential. Do not expose a public instance with real client data.
- `.env` is gitignored; the key stays server-side.
- The Go endpoint receives images for inference. Check the provider's retention/training terms before
  uploading sensitive material.
- For a public demo, use a disposable dataset/sample and add authentication (e.g. a reverse-proxy
  basic auth or an app-level login) before sharing widely.
- SQLite and the local filesystem mean **one instance**. Do not horizontally scale without moving to
  Postgres + object storage.

---

## Cost notes

- Hosting: a small Render/Railway/Fly instance or VPS is typically a few dollars per month.
- Inference: Go usage is metered against the plan's allowance. The six-image denim sample used roughly
  $0.07 list cost / $0.27 of Go allowance for classification plus report polish. Costs vary by model
  and image count.
- WeasyPrint PDF generation is CPU-bound but free; no external document service is required.

---

## Health check

```
GET /api/health
```

Returns provider/model configuration (never the key), engine version, and database path. Use it as
the platform health check.
