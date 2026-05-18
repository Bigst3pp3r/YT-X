import os
import uuid
import secrets
from datetime import datetime
from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from .config import settings
from .models import DownloadRequest, JobStatus
from .tasks import download_video, redis_client

app = FastAPI(title="YouTube + X Downloader")
templates_dir = os.path.join(os.path.dirname(__file__), "templates")
templates = Jinja2Templates(directory=templates_dir)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

security = HTTPBasic()

def verify_credentials(credentials: HTTPBasicCredentials = Depends(security)):
    if settings.BASIC_AUTH_USERNAME and settings.BASIC_AUTH_PASSWORD:
        correct_username = secrets.compare_digest(credentials.username, settings.BASIC_AUTH_USERNAME)
        correct_password = secrets.compare_digest(credentials.password, settings.BASIC_AUTH_PASSWORD)
        if not (correct_username and correct_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect credentials",
                headers={"WWW-Authenticate": "Basic"},
            )

def get_auth_dependency():
    if settings.BASIC_AUTH_USERNAME and settings.BASIC_AUTH_PASSWORD:
        return Depends(verify_credentials)
    return Depends(lambda: None)

@app.get("/", response_class=HTMLResponse)
async def index(request: Request, _=get_auth_dependency()):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/download", dependencies=[get_auth_dependency()])
async def create_download(req: DownloadRequest):
    job_id = str(uuid.uuid4())
    job_key = f"job:{job_id}"
    now = datetime.utcnow().isoformat()
    redis_client.hset(job_key, mapping={
        "status": "pending",
        "progress": 0,
        "file_path": "",
        "error_message": "",
        "url": req.url,
        "format": req.format,
        "quality": req.quality or "best",
        "platform": req.platform,
        "created_at": now
    })
    redis_client.expire(job_key, 3600)
    download_video.delay(job_id, req.url, req.format, req.quality or "best",
                         req.embed_metadata, req.platform)
    return {"job_id": job_id}

@app.get("/status/{job_id}", response_model=JobStatus, dependencies=[get_auth_dependency()])
async def get_status(job_id: str):
    job_data = redis_client.hgetall(f"job:{job_id}")
    if not job_data:
        raise HTTPException(status_code=404, detail="Job not found")
    job_data = {k.decode(): v.decode() for k, v in job_data.items()}
    return JobStatus(
        job_id=job_id,
        status=job_data.get("status", "unknown"),
        progress=int(job_data.get("progress", 0)),
        file_path=job_data.get("file_path") or None,
        error_message=job_data.get("error_message") or None,
        title=job_data.get("title") or None,
        format=job_data.get("format") or None,
        quality=job_data.get("quality") or None,
        url=job_data.get("url") or None,
        platform=job_data.get("platform") or None,
        created_at=job_data.get("created_at") or None
    )

@app.get("/download/{job_id}", dependencies=[get_auth_dependency()])
async def serve_download(job_id: str):
    job_data = redis_client.hgetall(f"job:{job_id}")
    if not job_data:
        raise HTTPException(status_code=404, detail="Job not found")
    job_data = {k.decode(): v.decode() for k, v in job_data.items()}
    if job_data.get("status") != "completed":
        raise HTTPException(status_code=400, detail="Download not completed")
    file_path = job_data.get("file_path")
    if not file_path or not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    real_download_dir = os.path.realpath(settings.DOWNLOAD_DIR)
    real_file_path = os.path.realpath(file_path)
    if not real_file_path.startswith(real_download_dir):
        raise HTTPException(status_code=403, detail="Access denied")
    return FileResponse(
        path=real_file_path,
        filename=os.path.basename(real_file_path),
        media_type='application/octet-stream',
        headers={"Content-Disposition": f"attachment; filename={os.path.basename(real_file_path)}"}
    )

@app.get("/jobs", response_model=list[JobStatus], dependencies=[get_auth_dependency()])
async def list_jobs():
    jobs = []
    for key in redis_client.scan_iter(match="job:*"):
        job_id = key.decode().split(":", 1)[1]
        job_data = redis_client.hgetall(key)
        if job_data:
            job_data = {k.decode(): v.decode() for k, v in job_data.items()}
            jobs.append(JobStatus(
                job_id=job_id,
                status=job_data.get("status", "unknown"),
                progress=int(job_data.get("progress", 0)),
                file_path=job_data.get("file_path") or None,
                error_message=job_data.get("error_message") or None,
                title=job_data.get("title") or None,
                format=job_data.get("format") or None,
                quality=job_data.get("quality") or None,
                url=job_data.get("url") or None,
                platform=job_data.get("platform") or None,
                created_at=job_data.get("created_at") or None
            ))
    jobs.sort(key=lambda j: j.created_at or "", reverse=True)
    return jobs

@app.delete("/jobs/clear", dependencies=[get_auth_dependency()])
async def clear_completed_failed():
    removed = 0
    for key in redis_client.scan_iter(match="job:*"):
        status = redis_client.hget(key, "status")
        if status and status.decode() in ("completed", "failed"):
            redis_client.delete(key)
            removed += 1
    return {"removed": removed}
