import re
from urllib.parse import urlparse, parse_qs
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError
from app.config import ANALYZE_TIMEOUT_SECONDS, DOWNLOAD_TIMEOUT_SECONDS, MAX_FILE_SIZE

ALLOWED_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be", "youtube-nocookie.com", "www.youtube-nocookie.com"}

class PublicError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)

def validate_youtube_url(raw: str) -> str:
    try:
        parsed = urlparse(raw.strip())
        host = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme not in ("http", "https") or host not in ALLOWED_HOSTS:
            raise ValueError()
        if parsed.username or parsed.password:
            raise ValueError()
        if host.endswith("youtu.be"):
            video_id = parsed.path.strip("/").split("/")[0]
        elif parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        else:
            match = re.match(r"^/(?:shorts|live|embed)/([A-Za-z0-9_-]{6,})", parsed.path)
            video_id = match.group(1) if match else ""
        if not re.fullmatch(r"[A-Za-z0-9_-]{6,}", video_id):
            raise ValueError()
        if "list" in parse_qs(parsed.query) and parsed.path != "/watch":
            raise ValueError()
        return f"https://www.youtube.com/watch?v={video_id}"
    except Exception:
        raise PublicError("Enter a valid individual YouTube video URL. Playlist links are not supported.")

def _base_opts(timeout: int):
    return {
        "quiet": True, "no_warnings": True, "noplaylist": True,
        "socket_timeout": 15, "retries": 2, "fragment_retries": 2,
        "extractor_retries": 1, "skip_download": True,
        "extractor_args": {"youtube": {"player_client": ["android", "web"]}},
        "logger": None,
    }

def analyze(raw_url: str):
    url = validate_youtube_url(raw_url)
    try:
        with YoutubeDL(_base_opts(ANALYZE_TIMEOUT_SECONDS)) as ydl:
            info = ydl.extract_info(url, download=False)
        if not info or info.get("_type") == "playlist":
            raise PublicError("Playlist URLs are not supported. Open an individual video.")
        heights = sorted({int(f["height"]) for f in info.get("formats", [])
                          if f.get("height") and f.get("vcodec") != "none"
                          and f.get("height") <= 4320})
        return {
            "id": str(info.get("id", "")),
            "title": str(info.get("title") or "YouTube video")[:300],
            "thumbnail": info.get("thumbnail"),
            "uploader": str(info.get("uploader") or info.get("channel") or "Unknown channel")[:160],
            "duration": info.get("duration"),
            "resolutions": [{"height": h, "label": f"{h}p"} for h in heights],
            "audio_formats": ["mp3", "m4a"],
        }
    except PublicError:
        raise
    except Exception as exc:
        raise PublicError(_friendly_error(exc))

def _friendly_error(exc):
    message = str(exc).lower()
    if any(x in message for x in ("private video", "private")):
        return "This video is private and cannot be accessed."
    if any(x in message for x in ("age-restricted", "sign in to confirm", "confirm your age")):
        return "This video is age-restricted or requires sign-in. YTFLOW does not bypass access controls."
    if any(x in message for x in ("unavailable", "removed", "not available")):
        return "This video is unavailable. It may have been removed or restricted."
    if "region" in message or "country" in message:
        return "This video is not available in this region."
    if "timed out" in message or "timeout" in message:
        return "The request timed out. Please try again."
    return "YTFLOW could not process this video. Check the URL and try again."

def download_media(url, media_type, quality, audio_format, output_template, progress_hook):
    safe_url = validate_youtube_url(url)
    opts = {
        "quiet": True, "no_warnings": True, "noplaylist": True,
        "outtmpl": output_template, "progress_hooks": [progress_hook],
        "socket_timeout": 20, "retries": 2, "fragment_retries": 2,
        "max_filesize": MAX_FILE_SIZE,
        "merge_output_format": "mp4",
        "restrictfilenames": True,
    }
    if media_type == "audio":
        if audio_format not in ("mp3", "m4a"):
            raise PublicError("Unsupported audio format.")
        if audio_format == "mp3" and quality not in ("128", "192", "256", "320"):
            raise PublicError("Unsupported MP3 quality.")
        opts.update({
            "format": "bestaudio/best",
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": audio_format,
                                **({"preferredquality": quality} if audio_format == "mp3" else {})}],
        })
    else:
        allowed = {"360", "480", "720", "1080", "best"}
        if quality not in allowed:
            raise PublicError("Unsupported video quality.")
        if quality == "best":
            opts["format"] = "bestvideo*+bestaudio/best"
        else:
            opts["format"] = f"bestvideo[height<={quality}]+bestaudio/best[height<={quality}]/best[height<={quality}]"
        opts["merge_output_format"] = "mp4"
    try:
        with YoutubeDL(opts) as ydl:
            ydl.download([safe_url])
    except Exception as exc:
        raise PublicError(_friendly_error(exc))
