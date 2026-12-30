import pandas as pd

from app.config import Settings
from app.pipeline import charts


def _settings(tmp_path) -> Settings:
    s = Settings(data_dir=tmp_path)
    for c in s.url_classes:
        s.class_dir(c, "processed").mkdir(parents=True, exist_ok=True)
        s.class_dir(c, "uploads").mkdir(parents=True, exist_ok=True)
    return s


def _write_final(s: Settings, url_class: str, rows: list[dict]) -> None:
    df = pd.DataFrame(rows)
    df.to_csv(s.class_dir(url_class, "processed") / charts.FINAL_CSV, index=False)


def test_top_organizations_payload(tmp_path):
    s = _settings(tmp_path)
    _write_final(s, "phish", [
        {"Organization": "CloudFlare Inc", "Latitude": 1.0, "Longitude": 2.0},
        {"Organization": "CloudFlare Inc", "Latitude": 1.0, "Longitude": 2.0},
        {"Organization": "Amazon.com Inc", "Latitude": None, "Longitude": None},
        {"Organization": "", "Latitude": None, "Longitude": None},
    ])
    out = charts.top_organizations(s)
    assert out is not None
    assert out["datasets"][2]["label"] == "Phishing"  # LABEL_ORDER index
    phish = out["datasets"][2]["data"]
    total = sum(phish)
    assert total == 3  # blank Organization row excluded


def test_top_registrars_mojibake_replacement(tmp_path):
    s = _settings(tmp_path)
    mojibake = "é˜¿é‡Œäº‘è®¡ç®—æœ‰é™å…¬å¸ï¼ˆä¸‡ç½‘ï¼‰"
    _write_final(s, "benign", [{"Registrar": mojibake}])
    out = charts.top_registrars(s)
    assert out is not None
    assert any(lbl.startswith("Alibaba Cloud") for lbl in out["labels"])


def test_geo_map_filters_invalid_coords(tmp_path):
    s = _settings(tmp_path)
    _write_final(s, "malware", [
        {"Latitude": 51.5, "Longitude": -0.12},
        {"Latitude": 999.0, "Longitude": 0.0},   # out of range
        {"Latitude": None, "Longitude": None},  # missing
    ])
    out = charts.geo_map(s)
    assert len(out["points"]) == 1
    assert out["points"][0]["label"] == "Malware"


def test_radar_returns_none_without_data(tmp_path):
    s = _settings(tmp_path)
    assert charts.lexical_radar(s) is None
    assert charts.host_radar(s) is None
