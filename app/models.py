from pydantic import BaseModel, Field
from typing import Optional, Literal

class DownloadRequest(BaseModel):
    url: str
    format: Literal["video", "audio"] = "video"
    quality: Optional[str] = "best"
    embed_metadata: bool = False
    platform: Literal["youtube", "x"] = "youtube"

class JobStatus(BaseModel):
    job_id: str
    status: str
    progress: int = 0
    file_path: Optional[str] = None
    error_message: Optional[str] = None
    title: Optional[str] = None
    format: Optional[str] = None
    quality: Optional[str] = None
    url: Optional[str] = None
    platform: Optional[str] = None      # new
    created_at: Optional[str] = None
