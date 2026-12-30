"""Stage 2: lexical URL features.

Port of top_lexical_features/get_top_lexical.py + get_more_features.py.
Input:  extracted_results.csv  (Original URL, Domain, IP)
Output: extended_results_with_features.csv + feature average stats
"""

import pandas as pd
from urllib.parse import urlparse

LEXICAL_FEATURES = [
    "URL Length",
    "Hostname Length",
    "Dot Count",
    "Path Length",
    "Digit count in host",
    "Number of subdirectories in path",
    "Average subdirectory length",
]


def _count_digits(hostname: str) -> int:
    return sum(c.isdigit() for c in hostname)


def _subdirectory_info(path: str) -> tuple[int, float]:
    if not path or path == "/":
        return 0, 0.0
    parts = [p for p in path.split("/") if p]
    count = len(parts)
    avg_len = sum(len(p) for p in parts) / count if count > 0 else 0.0
    return count, avg_len


def run(input_csv, out_dir) -> pd.DataFrame:
    """Returns the enriched DataFrame and writes it plus stats CSVs."""
    df = pd.read_csv(input_csv)

    url_lengths, host_lengths, dot_counts, path_lengths = [], [], [], []
    digit_counts, subdir_counts, avg_subdir_lengths = [], [], []

    for url in df["Original URL"].fillna(""):
        try:
            parsed = urlparse(str(url))
            hostname = parsed.hostname or ""
            path = parsed.path or ""
        except Exception:
            hostname, path = "", ""

        url_lengths.append(len(str(url)))
        host_lengths.append(len(hostname))
        dot_counts.append(str(url).count("."))
        path_lengths.append(len(path))

        digit_counts.append(_count_digits(hostname))
        subdirs, avg_len = _subdirectory_info(path)
        subdir_counts.append(subdirs)
        avg_subdir_lengths.append(avg_len)

    df["URL Length"] = url_lengths
    df["Hostname Length"] = host_lengths
    df["Dot Count"] = dot_counts
    df["Path Length"] = path_lengths
    df["Digit count in host"] = digit_counts
    df["Number of subdirectories in path"] = subdir_counts
    df["Average subdirectory length"] = avg_subdir_lengths

    out_dir.mkdir(parents=True, exist_ok=True)
    out_csv = out_dir / "extended_results_with_features.csv"
    df.to_csv(out_csv, index=False)

    base_features = ["URL Length", "Hostname Length", "Dot Count", "Path Length"]
    df[base_features].mean().rename("Average").rename_axis("Feature").to_csv(
        out_dir / "url_stats_averages.csv"
    )
    df[
        ["Digit count in host", "Number of subdirectories in path", "Average subdirectory length"]
    ].mean().rename("Average").rename_axis("Feature").to_csv(
        out_dir / "extra_features_stats.csv"
    )
    return df
