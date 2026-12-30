"""Orchestrates the full per-class pipeline for one upload job.

Stages (mirroring the original repo's script order):
  extract -> lexical -> dns -> geo -> whois -> combine
"""

import traceback
from pathlib import Path
from typing import Callable

from .. import db as db_module
from ..config import Settings
from . import charts as charts_module  # noqa: F401  (ensures import sanity)
from . import combine, host_features, lexical, urls

StageFn = Callable[[str, int, int], None]


def _report(db: db_module.Database, job_id: str):
    def report(stage: str, done: int, total: int, message: str | None = None):
        db.update_job(
            job_id, stage=stage, progress_done=done, progress_total=total,
            status="running", message=message,
        )
    return report


def run_class(url_class: str, job_id: str, database: db_module.Database,
              settings: Settings) -> None:
    report = _report(database, job_id)
    source_path = settings.source_urls_path(url_class)
    if source_path is None:
        database.update_job(
            job_id, status="failed",
            error=f"No urls.txt found for '{url_class}' (no upload or seed file)",
        )
        return
    work_dir = settings.class_dir(url_class, "processed")

    try:
        # -- Stage 1: extract domains/IPs -------------------------------------
        report("extract", 0, 0, "Extracting domains and IPs from URLs")
        extracted_csv = urls.run(source_path, work_dir,
                                 progress=lambda n: report("extract", n, 0))

        # -- Stage 2: lexical features (pure pandas, fast) ---------------------
        report("lexical", 0, 0, "Computing lexical URL features")
        df = lexical.run(extracted_csv, work_dir)
        report("lexical", len(df), len(df), "Lexical features complete")

        # -- Stage 3: DNS resolution + DNS metadata ---------------------------
        def dns_progress(done: int, total: int):
            report("dns", done, total, f"DNS lookups ({done}/{total} domains)")

        df = host_features.enrich_dns(df, database, settings, dns_progress)

        # -- Stage 4: geo / ASN enrichment -------------------------------------
        def geo_progress(done: int, total: int):
            report("geo", done, total, f"Geo lookups ({done}/{total} IPs)")

        df = host_features.enrich_geo(df, database, settings, geo_progress)

        # -- Stage 5: WHOIS (dates + registrar + registrant, single pass) ------
        def whois_progress(done: int, total: int):
            report("whois", done, total, f"WHOIS lookups ({done}/{total} domains)")

        df = host_features.enrich_whois(df, database, settings, whois_progress)

        # -- Stage 6: combine + days-until-expiration --------------------------
        report("combine", 0, 0, "Finalizing dataset")
        combine.run(df, work_dir)

        report("done", 1, 1, "Pipeline complete — charts updated")
        database.update_job(job_id, status="done")
    except Exception:
        database.update_job(
            job_id, status="failed", error=traceback.format_exc(limit=8)
        )
        raise
