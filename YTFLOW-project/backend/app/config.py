import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = Path(os.getenv("DOWNLOAD_DIR", str(APP_DIR.parent / "downloads"))).resolve()
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE_BYTES", str(1024 * 1024 * 1024)))
MAX_CONCURRENT_JOBS = max(1, int(os.getenv("MAX_CONCURRENT_JOBS", "1")))
JOB_TTL_SECONDS = max(300, int(os.getenv("JOB_TTL_SECONDS", "3600")))
ANALYZE_TIMEOUT_SECONDS = max(15, int(os.getenv("ANALYZE_TIMEOUT_SECONDS", "45")))
DOWNLOAD_TIMEOUT_SECONDS = max(60, int(os.getenv("DOWNLOAD_TIMEOUT_SECONDS", "1800")))
CORS_ORIGINS = [x.strip() for x in os.getenv("CORS_ORIGINS", "*").split(",") if x.strip()]
