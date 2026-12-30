from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..config import Settings, get_settings
from ..state import get_runner

router = APIRouter(prefix="/api", tags=["runs"])


class RunRequest(BaseModel):
    url_class: str


@router.post("/runs")
def start_run(req: RunRequest, settings: Settings = Depends(get_settings)):
    """Run the pipeline on the existing source for a class (upload or seed).

    Unlike /api/uploads this does not require a file — it processes whatever
    source_urls_path() resolves to.
    """
    if req.url_class not in settings.url_classes:
        raise HTTPException(400, f"url_class must be one of {settings.url_classes}")

    runner = get_runner()
    if settings.source_urls_path(req.url_class) is None:
        raise HTTPException(404, f"No urls.txt found for '{req.url_class}'")

    active = runner.db.active_job()
    if active and active["status"] not in ("done", "failed", "cancelled"):
        raise HTTPException(
            409,
            f"A pipeline job is already running ({active['id']} for {active['url_class']}).",
        )

    job_id = runner.submit(req.url_class)
    return {"job_id": job_id, "url_class": req.url_class, "status": "queued"}
