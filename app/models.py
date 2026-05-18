from pydantic import BaseModel
from typing import Optional, Literal

class DownloadRequest(BaseModel):
    url: str
    format: Literal["video", "audio"] = "video"
    quality: Optional[str] = "best"
    embed_metadata: bool = False

class JobStatus(BaseModel):
    job_id: str
    status: str
    progress: int = 0
    file_path: Optional[str] = None
    error_message: Optional[str] = None
    title: Optional[str] = None       # file name without extension
    format: Optional[str] = None      # video/audio
    quality: Optional[str] = None     # quality setting
    url: Optional[str] = None         # original URL
    created_at: Optional[str] = None  # ISO timestamp
