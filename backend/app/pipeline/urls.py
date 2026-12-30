"""Stage 1: urls.txt -> extracted_results.csv

Port of datasets_work/*/domain-vs_ip_hostnames/extract_IPs_and_domains.py.
Extracts the domain or IP embedded in each URL's authority component.
"""

import csv
import re
from pathlib import Path

IP_PATTERN = re.compile(r"\b\d{1,3}(\.\d{1,3}){3}\b")
# Source: https://forum.keyboardmaestro.com/t/extract-domain-from-url-with-regex/15736/3
DOMAIN_PATTERN = re.compile(
    r"http(?:s?)://.*?([^\.\/]+?\.[^\.]+?(?:\.\w{2})?)(?:\/|$)"
)

COLUMNS = ["Original URL", "Domain", "IP"]


def extract_row(url: str) -> tuple[str, str, str]:
    url = url.strip()
    ip_match = IP_PATTERN.search(url)
    domain_match = DOMAIN_PATTERN.search(url)
    if ip_match:
        return url, "", ip_match.group()
    if domain_match:
        return url, domain_match.group(1), ""
    return url, "", ""


def run(urls_path: Path, out_dir: Path, progress=None) -> Path:
    """Read urls.txt, write extracted_results.csv + hostname_counts.csv."""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_csv = out_dir / "extracted_results.csv"
    counts_csv = out_dir / "hostname_counts.csv"

    ip_count = domain_count = other_count = 0
    with open(urls_path, newline="", encoding="utf-8", errors="replace") as fin, \
         open(out_csv, "w", newline="", encoding="utf-8") as fout:
        writer = csv.writer(fout)
        writer.writerow(COLUMNS)
        for i, line in enumerate(fin):
            url = line.strip()
            if not url:
                continue
            row_url, domain, ip = extract_row(url)
            writer.writerow([row_url, domain, ip])
            if ip:
                ip_count += 1
            elif domain:
                domain_count += 1
            else:
                other_count += 1
            if progress and (i + 1) % 1000 == 0:
                progress(i + 1)

    with open(counts_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["IP-based", "Domain-based", "Other"])
        writer.writerow([ip_count, domain_count, other_count])

    return out_csv
