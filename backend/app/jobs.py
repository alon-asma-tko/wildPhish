"""Background job runner.

Phase 1: single in-process worker thread, one job at a time (the pipeline is
network-bound and polite-rate-limited, so parallelism buys little).

Upgrade path (documented in docs/WEBAPP_PLAN.md): APScheduler for scheduled
runs, Celery/RQ + Redis if multi-worker deployment is ever needed. Both plug
into the same runner.run_class entrypoint.
"""

import threading

from . import db as db_module
from .config import Settings
from .pipeline.runner import run_class


class JobRunner:
    def __init__(self, database: db_module.Database, settings: Settings):
        self.db = database
        self.settings = settings
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    @property
    def busy(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def submit(self, url_class: str) -> str:
        job_id = self.db.create_job(url_class)
        thread = threading.Thread(
            target=self._execute, args=(job_id, url_class), daemon=True,
            name=f"pipeline-{url_class}",
        )
        with self._lock:
            self._thread = thread
        thread.start()
        return job_id

    def _execute(self, job_id: str, url_class: str) -> None:
        try:
            run_class(url_class, job_id, self.db, self.settings)
        except Exception:
            # run_class already recorded the failure; keep the worker alive
            pass
        finally:
            with self._lock:
                self._thread = None
