<<<<<<< HEAD
# YTFLOW

A self-hostable YouTube media utility built with Next.js, FastAPI, yt-dlp and FFmpeg. It supports individual YouTube video URLs, metadata analysis, MP3 extraction and MP4 video downloads where the source exposes compatible formats.

> Use only for media you own or are legally and contractually authorized to download. This project does not bypass DRM, private-video restrictions, sign-in requirements, or other access controls.

## Architecture

- `frontend/`: Next.js 15, React, TypeScript, Tailwind CSS.
- `backend/`: FastAPI REST API, yt-dlp processing and FFmpeg.
- No database. Job state is held in memory; downloaded files live in a temporary directory.
- One worker by default. Set limits conservatively on small hosts.

## Local development

### 1. Requirements

- Python 3.11+
- Node.js 20+
- FFmpeg (`ffmpeg` and `ffprobe`) installed and available on PATH.

### 2. Start the API

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 7860
```

API docs: http://localhost:7860/docs

### 3. Start the frontend

```bash
cd frontend
cp .env.example .env.local
# Keep NEXT_PUBLIC_API_BASE_URL=http://localhost:7860 for local use
npm install
npm run dev
```

Open http://localhost:3000.

## API

### `POST /api/analyze`

Request:
```json
{"url":"https://www.youtube.com/watch?v=VIDEO_ID"}
```
Returns title, thumbnail, uploader, duration, available video heights and audio options.

### `POST /api/download`

Request:
```json
{"url":"https://youtu.be/VIDEO_ID","media_type":"video","quality":"720"}
```
`media_type` is `audio` or `video`; optional `audio_format` is `mp3` (default) or `m4a`. Audio qualities: `128`, `192`, `256`, `320` (MP3 kbps; ignored for M4A). Video qualities: `360`, `480`, `720`, `1080`, `best`. The API returns a unique `job_id`.

### `GET /api/status/{job_id}`

Returns `queued`, `starting`, `downloading`, `processing`, `ready`, or `error`, with available progress fields.

### `GET /api/file/{job_id}`

Streams the completed file as an attachment. The job and file expire after `JOB_TTL_SECONDS`.

### `GET /health`

Liveness check. Interactive OpenAPI documentation is at `/docs`.

## Configuration

Backend environment variables:

| Variable | Default | Meaning |
|---|---:|---|
| `DOWNLOAD_DIR` | `backend/downloads` | Temporary job storage |
| `MAX_FILE_SIZE_BYTES` | `1073741824` | Maximum media size (1 GiB) |
| `MAX_CONCURRENT_JOBS` | `1` | Simultaneous processing jobs |
| `JOB_TTL_SECONDS` | `3600` | Job/file expiry |
| `ANALYZE_TIMEOUT_SECONDS` | `45` | Analysis timeout setting |
| `DOWNLOAD_TIMEOUT_SECONDS` | `1800` | Maximum download processing time, checked during transfer |
| `CORS_ORIGINS` | `*` | Comma-separated frontend origins |
| `LOG_LEVEL` | `INFO` | Server logging level |

Frontend:
- `NEXT_PUBLIC_API_BASE_URL`: public URL of the FastAPI service, without a trailing slash.

For production, set `CORS_ORIGINS` to your exact frontend origin(s), e.g. `https://ytflow.pages.dev`.

## Deployment

### Backend: Hugging Face Spaces (Docker)

1. Create a new Hugging Face Space and choose **Docker**.
2. Upload the contents of `backend/` as the Space repository root (the Dockerfile must be at repository root).
3. Configure environment variables in Space Settings.
4. The container listens on port `7860`.
5. Set `MAX_CONCURRENT_JOBS=1`, `MAX_FILE_SIZE_BYTES` to a value suitable for the Space disk, and a short `JOB_TTL_SECONDS`.
6. Use the Space URL as `NEXT_PUBLIC_API_BASE_URL` in the frontend build environment.

Important: ephemeral container storage and in-memory jobs are lost when a Space sleeps, restarts, or rebuilds. Files are not durable.

### Frontend: Vercel

1. Import the GitHub repository into Vercel.
2. Set the project root directory to `frontend`.
3. Set `NEXT_PUBLIC_API_BASE_URL` to the deployed backend URL.
4. Deploy. The frontend is a static-friendly Next.js app and does not require a database.

Cloudflare Pages can also host the frontend, but use a compatible Next.js deployment adapter and verify the current Pages/Workers limits before deployment.

### GitHub

Push the repository root (`ytflow/`) to GitHub. Do not commit `.env` files, virtual environments, `node_modules`, or downloaded media.

## Testing

Run backend tests after installing dependencies:

```bash
cd backend
pytest -q
```

Basic API smoke tests:
```bash
curl http://localhost:7860/health
curl -X POST http://localhost:7860/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://www.youtube.com/watch?v=BaW_utikgxk"}'
```

Then use the browser workflow to analyze a video you are authorized to download, create an MP3 job and an MP4 job, poll `/api/status/{job_id}`, and retrieve `/api/file/{job_id}`. Confirm output with `ffprobe`.

## Operational limitations and hardening notes

- Free hosts are not unlimited: expect CPU, RAM, disk, bandwidth, execution-time, sleeping and uptime constraints. A public downloader can quickly exceed free allowances. There is no guarantee of permanent free hosting or uninterrupted service.
- No artificial per-user quota is implemented. The service enforces a server-wide concurrent-job cap and a maximum file size to protect shared resources.
- Job records are in memory, so restarts invalidate active jobs. Temporary files are cleaned up when the API receives requests and on a best-effort basis.
- This starter does not provide a distributed queue, persistent object storage, CAPTCHA, IP rate limiting, or multi-instance coordination. Add a reverse proxy/WAF rate limit and persistent queue/storage before operating at meaningful public scale.
- A single-process worker model is intentional for small free containers. Do not scale multiple replicas without replacing in-memory state and local files with shared infrastructure.
- yt-dlp extraction can change as YouTube changes. Keep yt-dlp updated and monitor extraction failures.
- The download timeout is checked during yt-dlp progress callbacks. For production-grade hard termination even when a downloader stalls without callbacks, use a supervised worker process or queue.
- The backend validates YouTube hostnames, normalizes to a video watch URL, disallows playlists, uses yt-dlp's YouTube extractor, avoids user-supplied shell commands and does not accept arbitrary media URLs. This reduces SSRF exposure but is not a substitute for network egress controls in a hostile public deployment.

## Troubleshooting

- **FFmpeg not found:** ensure the `ffmpeg` binary is installed. The Docker image installs it.
- **CORS error:** set `CORS_ORIGINS` to the exact deployed frontend origin.
- **Space sleeps/restarts:** wake/redeploy the Space; in-flight jobs and files are lost.
- **Video unavailable:** the source may be deleted, private, region-limited, age-restricted or otherwise inaccessible. YTFLOW does not bypass restrictions.
- **No 1080p option:** only source formats actually returned by yt-dlp are selectable.
- **Extraction breaks:** update yt-dlp and rebuild/redeploy the backend.
- **Disk full:** lower `MAX_FILE_SIZE_BYTES`, reduce concurrency and shorten job TTL.

## License

Choose and add a license appropriate to your distribution and jurisdiction before publishing.
=======
# ytflow
YTFLOW - YouTube Video and Audio Downloader
>>>>>>> 5371fa1a0034fafc361070523ac2e470e6eef9f9
