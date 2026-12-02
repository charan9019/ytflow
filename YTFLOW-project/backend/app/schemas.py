from typing import Literal, Optional
from pydantic import BaseModel, Field, HttpUrl, field_validator

class AnalyzeRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)

class DownloadRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)
    media_type: Literal["audio", "video"]
    quality: str = Field(min_length=1, max_length=20)
    audio_format: Literal["mp3", "m4a"] = "mp3"

class VideoFormat(BaseModel):
    height: int
    label: str

class VideoMetadata(BaseModel):
    id: str
    title: str
    thumbnail: Optional[str] = None
    uploader: Optional[str] = None
    duration: Optional[int] = None
    resolutions: list[VideoFormat]
    audio_formats: list[str] = ["mp3", "m4a"]
