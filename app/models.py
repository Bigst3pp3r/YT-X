from pydantic import BaseModel, Field
from typing import Optional, Literal

class DownloadRequest(BaseModel):
    url: str
    format: Literal["video", "audio"] = "video"
    # New: quality selection (only relevant for video)
    quality: Optional[str] = "best"   # "best", "1080p", "720p", "480p", etc.

class JobStatus(BaseModel):
    job_id: str
    status: str
    progress: int = 0
    file_path: Optional[str] = None
    error_message: Optional[str] = None
