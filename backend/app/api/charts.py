from fastapi import APIRouter, Depends

from ..config import Settings, get_settings
from ..pipeline import charts

router = APIRouter(prefix="/api/charts", tags=["charts"])


@router.get("/lexical-radar")
def lexical_radar(settings: Settings = Depends(get_settings)):
    return {"chart": charts.lexical_radar(settings)}


@router.get("/host-radar")
def host_radar(settings: Settings = Depends(get_settings)):
    return {"chart": charts.host_radar(settings)}


@router.get("/geo-map")
def geo_map(settings: Settings = Depends(get_settings)):
    # run in threadpool — pandas scan of ~30k rows shouldn't block the loop
    return {"chart": charts.geo_map(settings)}


@router.get("/top-organizations")
def top_organizations(settings: Settings = Depends(get_settings)):
    return {"chart": charts.top_organizations(settings)}


@router.get("/top-registrars")
def top_registrars(settings: Settings = Depends(get_settings)):
    return {"chart": charts.top_registrars(settings)}
