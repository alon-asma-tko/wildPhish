from fastapi import APIRouter, Depends, HTTPException

from ..config import Settings, get_settings
from ..state import get_runner

router = APIRouter(prefix="/api", tags=["jobs"])


@router.get("/jobs")
def list_jobs(limit: int = 20):
    return {"jobs": get_runner().db.list_jobs(limit=limit)}


@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    job = get_runner().db.get_job(job_id)
    if not job:
        raise HTTPException(404, "job not found")
    return job
