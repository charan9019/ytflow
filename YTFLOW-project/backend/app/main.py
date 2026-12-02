import logging, os, shutil, threading, time, uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from app.config import DOWNLOAD_DIR, MAX_CONCURRENT_JOBS, JOB_TTL_SECONDS, MAX_FILE_SIZE, DOWNLOAD_TIMEOUT_SECONDS
from app.schemas import AnalyzeRequest, DownloadRequest
from app.services.youtube import analyze, download_media, validate_youtube_url, PublicError

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("ytflow")
app = FastAPI(title="YTFLOW API", version="1.0.0", description="YouTube media processing API")
origins = ["*"] if "*" in __import__("app.config", fromlist=["CORS_ORIGINS"]).CORS_ORIGINS else __import__("app.config", fromlist=["CORS_ORIGINS"]).CORS_ORIGINS
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False,
                   allow_methods=["GET", "POST"], allow_headers=["*"])
executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENT_JOBS)
jobs = {}
lock = threading.RLock()
semaphore = threading.BoundedSemaphore(MAX_CONCURRENT_JOBS)

def cleanup():
    now = time.time()
    with lock:
        expired = [key for key, job in jobs.items() if now - job["created_at"] > JOB_TTL_SECONDS]
        for key in expired:
            job = jobs.pop(key)
            try:
                if job.get("directory"):
                    shutil.rmtree(job["directory"], ignore_errors=True)
            except Exception:
                log.exception("Cleanup failed for job %s", key)
    # Remove abandoned directories after restarts too.
    for path in DOWNLOAD_DIR.iterdir():
        try:
            if path.is_dir() and now - path.stat().st_mtime > JOB_TTL_SECONDS:
                shutil.rmtree(path, ignore_errors=True)
        except OSError:
            pass

def progress_hook(job_id, started_at):
    def update(data):
        if time.time() - started_at > DOWNLOAD_TIMEOUT_SECONDS:
            raise PublicError("The download exceeded the server processing time limit.")
        with lock:
            job = jobs.get(job_id)
            if not job: return
            status = data.get("status")
            if status == "downloading":
                total = data.get("total_bytes") or data.get("total_bytes_estimate")
                downloaded = data.get("downloaded_bytes", 0)
                job.update(status="downloading",
                           progress=round(downloaded * 100 / total, 1) if total else None,
                           downloaded_bytes=downloaded,
                           total_bytes=total,
                           speed=data.get("speed"),
                           eta=data.get("eta"))
                if downloaded > MAX_FILE_SIZE:
                    raise PublicError("The file exceeds the configured server size limit.")
            elif status == "finished":
                job.update(status="processing", progress=100, message="Finalizing media with FFmpeg")
    return update

def run_job(job_id, request):
    job_dir = DOWNLOAD_DIR / job_id
    try:
        job_dir.mkdir(parents=True, exist_ok=False)
        with lock:
            jobs[job_id]["directory"] = str(job_dir)
            jobs[job_id]["status"] = "starting"
        template = str(job_dir / "%(title).150B-%(id)s.%(ext)s")
        download_media(request.url, request.media_type, request.quality, request.audio_format, template,
                       progress_hook(job_id, time.time()))
        candidates = [p for p in job_dir.iterdir() if p.is_file() and not p.name.endswith((".part", ".ytdl"))]
        if not candidates:
            raise PublicError("The media file was not created. Please try another quality.")
        final_file = max(candidates, key=lambda p: p.stat().st_size)
        if final_file.stat().st_size > MAX_FILE_SIZE:
            raise PublicError("The processed file exceeds the configured server size limit.")
        with lock:
            jobs[job_id].update(status="ready", progress=100, file_path=str(final_file),
                                filename=final_file.name, file_size=final_file.stat().st_size)
    except Exception as exc:
        log.warning("Job %s failed: %s", job_id, exc)
        with lock:
            if job_id in jobs:
                jobs[job_id].update(status="error",
                    error=exc.message if isinstance(exc, PublicError) else "Download failed. Please try again.")
        shutil.rmtree(job_dir, ignore_errors=True)
    finally:
        semaphore.release()

@app.get("/")
def root():
    return {"service": "YTFLOW API", "status": "online", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/analyze")
def api_analyze(body: AnalyzeRequest):
    cleanup()
    try:
        validate_youtube_url(body.url)
        return analyze(body.url)
    except PublicError as exc:
        raise HTTPException(status_code=400, detail=exc.message)

@app.post("/api/download", status_code=202)
def api_download(body: DownloadRequest):
    cleanup()
    try:
        clean_url = validate_youtube_url(body.url)
    except PublicError as exc:
        raise HTTPException(status_code=400, detail=exc.message)
    if not semaphore.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="The server is busy. Please try again shortly.")
    job_id = uuid.uuid4().hex
    with lock:
        jobs[job_id] = {"id": job_id, "status": "queued", "progress": None,
                        "created_at": time.time(), "directory": None, "error": None,
                        "downloaded_bytes": 0, "total_bytes": None, "speed": None, "eta": None}
    normalized = body.model_copy(update={"url": clean_url})
    try:
        executor.submit(run_job, job_id, normalized)
    except Exception:
        semaphore.release()
        with lock: jobs.pop(job_id, None)
        raise HTTPException(status_code=503, detail="Could not start the download. Please retry.")
    return {"job_id": job_id, "status": "queued"}

@app.get("/api/status/{job_id}")
def api_status(job_id: str):
    cleanup()
    with lock:
        job = jobs.get(job_id)
        if not job: raise HTTPException(status_code=404, detail="This download job has expired or does not exist.")
        return {k: job.get(k) for k in ("id", "status", "progress", "downloaded_bytes",
                "total_bytes", "speed", "eta", "error", "filename", "file_size", "message")}

@app.get("/api/file/{job_id}")
def api_file(job_id: str):
    cleanup()
    with lock:
        job = jobs.get(job_id)
        if not job: raise HTTPException(status_code=404, detail="This download job has expired.")
        path = job.get("file_path")
        filename = job.get("filename")
        status = job.get("status")
    if status != "ready" or not path or not Path(path).is_file():
        raise HTTPException(status_code=409, detail="Your file is not ready yet.")
    return FileResponse(path, filename=filename, media_type="application/octet-stream")

@app.on_event("shutdown")
def shutdown():
    executor.shutdown(wait=False, cancel_futures=True)
