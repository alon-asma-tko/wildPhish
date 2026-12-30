"""Chart data layer — produces JSON payloads equivalent to the matplotlib scripts.

Replaces:
- datasets_work/visualise.py               -> lexical_radar
- datasets_work/combined_charts/hostBasedRadar.py -> host_radar
- datasets_work/make_map1.py               -> geo_map
- datasets_work/combined_charts/ASs/stackedBars.py      -> top_organizations
- datasets_work/combined_charts/registrars/stackedBars.py -> top_registrars
"""

from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Settings
from .lexical import LEXICAL_FEATURES

CLASSES = ["benign", "malware", "phish"]
LABELS = {"benign": "Benign", "malware": "Malware", "phish": "Phishing"}
CLASS_COLORS = {"Benign": "#008000", "Malware": "#FF0000", "Phishing": "#FFA500"}
LABEL_ORDER = ["Benign", "Malware", "Phishing"]

HOST_FEATURES = [
    "Domain Age (days)", "DNS TTL", "IP Count", "NS Count", "Days Until Expiration",
]

LEXICAL_CSV = "extended_results_with_features.csv"
FINAL_CSV = "domain_with_expiration_calculated.csv"

# Mojibake cleanup carried over from registrars/stackedBars.py
REGISTRAR_REPLACEMENTS = {
    "é˜¿é‡Œäº‘è®¡ç®—æœ‰é™å…¬å¸ï¼ˆä¸‡ç½‘ï¼‰": "Alibaba Cloud (Wanwang)",
}


def _processed_dir(settings: Settings, url_class: str) -> Path:
    return settings.class_dir(url_class, "processed")


def _load_final(settings: Settings, url_class: str) -> pd.DataFrame | None:
    path = _processed_dir(settings, url_class) / FINAL_CSV
    if not path.exists():
        return None
    df = pd.read_csv(path)
    df["Label"] = LABELS[url_class]
    return df


def _load_all_final(settings: Settings) -> pd.DataFrame:
    frames = [df for c in CLASSES if (df := _load_final(settings, c)) is not None]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def _radar_payload(df: pd.DataFrame, features: list[str], title: str) -> dict | None:
    present = [f for f in features if f in df.columns]
    if df.empty or not present:
        return None
    grouped = df.groupby("Label")[present].mean()
    grouped = grouped.reindex(LABEL_ORDER).dropna(how="all")
    if grouped.empty:
        return None

    # Z-score normalize across classes (StandardScaler semantics, ddof=0)
    values = grouped.values.astype(float)
    means = np.nanmean(values, axis=0)
    stds = np.nanstd(values, axis=0)
    stds[stds == 0] = 1.0
    z = (values - means) / stds
    z = np.nan_to_num(z)

    return {
        "title": title,
        "labels": present,
        "datasets": [
            {"label": idx, "data": [round(float(v), 4) for v in row],
             "color": CLASS_COLORS.get(idx, "#999")}
            for idx, row in zip(grouped.index, z)
        ],
    }


def lexical_radar(settings: Settings) -> dict | None:
    frames = []
    for c in CLASSES:
        path = _processed_dir(settings, c) / LEXICAL_CSV
        if path.exists():
            df = pd.read_csv(path)
            df["Label"] = LABELS[c]
            frames.append(df)
    if not frames:
        return None
    return _radar_payload(
        pd.concat(frames, ignore_index=True), LEXICAL_FEATURES,
        "Lexical Features — Standardized (Z-score) Values by URL Type",
    )


def host_radar(settings: Settings) -> dict | None:
    return _radar_payload(
        _load_all_final(settings), HOST_FEATURES,
        "Host-Based Features — Standardized (Z-score) Values by URL Type",
    )


def geo_map(settings: Settings) -> dict:
    df = _load_all_final(settings)
    points = []
    if df.empty or "Latitude" not in df.columns:
        return {"points": points}
    df = df.dropna(subset=["Latitude", "Longitude"])
    df = df[
        df["Latitude"].between(-90, 90) & df["Longitude"].between(-180, 180)
    ]
    for row in df[["Latitude", "Longitude", "Label"]].itertuples(index=False):
        points.append({
            "lat": float(row.Latitude),
            "lon": float(row.Longitude),
            "label": row.Label,
        })
    return {"points": points, "colors": CLASS_COLORS}


def _truncate_org(name) -> str:
    """Port of ASs/stackedBars.py truncate_name."""
    if pd.isna(name):
        return "Unknown"
    name = str(name).strip()
    parts = name.split(" ", 1)
    if len(parts) == 2:
        after = parts[1][:12]
        return after + (".." if len(parts[1]) > 12 else "")
    return name[:12] + (".." if len(name) > 12 else "")


def _truncate_registrar(name) -> str:
    """Port of registrars/stackedBars.py label truncation."""
    name = str(name).strip()
    return name[:13] + "…" if len(name) > 20 else name


def _top_stacked(df: pd.DataFrame, column: str, top_n: int,
                 truncate) -> dict | None:
    if df.empty or column not in df.columns:
        return None
    df = df.copy()
    df[column] = df[column].astype(str).str.strip()
    df = df[~df[column].isin(["", "nan", "NaN", "None"])]
    if df.empty:
        return None
    if column == "Registrar":
        df[column] = df[column].replace(REGISTRAR_REPLACEMENTS)

    counts = df.groupby([column, "Label"]).size().unstack(fill_value=0)
    top_idx = counts.sum(axis=1).nlargest(top_n).index
    top_data = counts.loc[top_idx].reindex(columns=LABEL_ORDER, fill_value=0)

    labels = [truncate(n) for n in top_data.index]
    return {
        "title": f"Top {top_n} {column == 'Organization' and 'AS Organizations' or 'Registrars'} by URL Type (Log Scale)",
        "xLabel": "AS Organization" if column == "Organization" else "Registrar",
        "labels": labels,
        "datasets": [
            {"label": label, "data": [int(v) for v in top_data[label]],
             "color": CLASS_COLORS[label]}
            for label in LABEL_ORDER
        ],
    }


def top_organizations(settings: Settings) -> dict | None:
    return _top_stacked(_load_all_final(settings), "Organization", 25, _truncate_org)


def top_registrars(settings: Settings) -> dict | None:
    return _top_stacked(_load_all_final(settings), "Registrar", 25, _truncate_registrar)
