"""Stage 4: finalize the per-class dataset.

Port of combinedCSVs/combine_CSVs.py + addDates.py + finalDataset/averages.py —
collapsed into one step since the ported pipeline builds a single DataFrame
instead of merging many intermediate CSVs.
"""

from datetime import datetime
from pathlib import Path

import pandas as pd

FINAL_CSV = "domain_with_expiration_calculated.csv"


def run(df: pd.DataFrame, out_dir) -> pd.DataFrame:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = df.copy()
    today = pd.Timestamp(datetime.now().date())
    df["Checked Date"] = today.date().isoformat()

    df["Domain Expiration Date"] = (
        df["Domain Expiration Date"].astype(str).str.strip().replace({"nan": None, "None": None})
    )
    df["Domain Expiration Date"] = pd.to_datetime(df["Domain Expiration Date"], errors="coerce")
    df["Days Until Expiration"] = (df["Domain Expiration Date"] - today).dt.days

    out_csv = out_dir / FINAL_CSV
    df.to_csv(out_csv, index=False)

    avg_cols = [
        "Domain Age (days)", "DNS TTL", "IP Count", "NS Count", "Days Until Expiration",
    ]
    present = [c for c in avg_cols if c in df.columns]
    if present:
        df[present].mean(numeric_only=True).rename("Average").rename_axis("Metric").to_csv(
            out_dir / "domain_column_averages.csv"
        )
    return df
