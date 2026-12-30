from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from ..config import Settings, get_settings
from ..state import get_runner

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/summary")
def summary(settings: Settings = Depends(get_settings)):
    runner = get_runner()
    counts = {}
    for c in settings.url_classes:
        upload = settings.class_dir(c, "uploads") / "urls.txt"
        seed = settings.class_dir(c, "seed") / "urls.txt"
        final_csv = settings.class_dir(c, "processed") / "domain_with_expiration_calculated.csv"
        source = "upload" if upload.exists() else ("seed" if seed.exists() else None)
        src = upload if upload.exists() else seed
        counts[c] = {
            "source": source,
            "url_count": sum(1 for _ in open(src, "rb")) if src and src.exists() else 0,
            "processed": final_csv.exists(),
        }
    active = runner.db.active_job()
    return {
        "classes": counts,
        "active_job": active,
        "cache": runner.db.cache_stats(),
        "runner_busy": runner.busy,
    }
