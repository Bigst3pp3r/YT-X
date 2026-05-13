import redis
from celery import Celery
from .config import settings
from .utils import run_download

# Celery app
app = Celery(
    'tasks',
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

# Separate Redis client for job status (easier hash ops)
redis_client = redis.Redis.from_url(settings.REDIS_URL)

@app.task(bind=True, max_retries=1)
def download_video(self, job_id: str, url: str, fmt: str, quality: str = "best"):
    """
    Celery task that runs the download and updates job status in Redis.
    """
    job_key = f"job:{job_id}"
    def update_progress(percent):
        redis_client.hset(job_key, mapping={
            "status": "running",
            "progress": percent,
            "file_path": "",
            "error_message": ""
        })

    try:
        success, result = run_download(
            url, fmt, settings.DOWNLOAD_DIR,
            quality=quality, 
            progress_callback=update_progress
        )
        if success:
            redis_client.hset(job_key, mapping={
                "status": "completed",
                "progress": 100,
                "file_path": result,
                "error_message": ""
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
        raise self.retry(exc=exc)

    # Set TTL for job data (1 hour)
    redis_client.expire(job_key, 3600)
