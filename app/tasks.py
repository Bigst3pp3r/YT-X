import os
import redis
from celery import Celery
from datetime import datetime
from .config import settings
from .utils import run_download

app = Celery('tasks', broker=settings.REDIS_URL, backend=settings.REDIS_URL)
redis_client = redis.Redis.from_url(settings.REDIS_URL)

@app.task(bind=True, max_retries=1)
def download_video(self, job_id: str, url: str, fmt: str, quality: str = "best",
                   embed_metadata: bool = False, platform: str = "youtube"):
    job_key = f"job:{job_id}"

    now = datetime.utcnow().isoformat()
    redis_client.hset(job_key, mapping={
        "status": "running",
        "progress": 0,
        "file_path": "",
        "error_message": "",
        "url": url,
        "format": fmt,
        "quality": quality,
        "platform": platform,
        "created_at": now
    })

    def update_progress(percent):
        redis_client.hset(job_key, mapping={
            "status": "running",
            "progress": percent
        })

    try:
        success, result = run_download(
            url, fmt, settings.DOWNLOAD_DIR,
            quality=quality,
            embed_metadata=embed_metadata,
            platform=platform,
            progress_callback=update_progress
        )
        if success:
            title = os.path.splitext(os.path.basename(result))[0]
            redis_client.hset(job_key, mapping={
                "status": "completed",
                "progress": 100,
                "file_path": result,
                "error_message": "",
                "title": title
            })
        else:
            redis_client.hset(job_key, mapping={
                "status": "failed",
                "progress": 0,
                "file_path": "",
                "error_message": result
            })
    except Exception as exc:
        redis_client.hset(job_key, mapping={
            "status": "failed",
            "progress": 0,
            "file_path": "",
            "error_message": str(exc)
        })

    redis_client.expire(job_key, 3600)
