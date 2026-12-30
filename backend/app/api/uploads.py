from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from ..config import Settings, get_settings
from ..ingestion import uploads as uploads_module
from ..state import get_runner

router = APIRouter(prefix="/api", tags=["uploads"])


@router.post("/uploads")
async def upload_urls(
    url_class: str = Form(...),
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
):
    if url_class not in settings.url_classes:
        raise HTTPException(400, f"url_class must be one of {settings.url_classes}")

    runner = get_runner()
    active = runner.db.active_job()
    if active and active["status"] not in ("done", "failed", "cancelled"):
        raise HTTPException(
            409,
            f"A pipeline job is already running ({active['id']} for {active['url_class']}). "
            "Wait for it to finish before uploading again.",
        )

    data = await file.read()
    try:
        uploads_module.save_upload(data, file.filename or "urls.txt", url_class, settings)
    except ValueError as exc:
        raise HTTPException(400, str(exc))

    job_id = runner.submit(url_class)
    return {"job_id": job_id, "url_class": url_class, "status": "queued"}
