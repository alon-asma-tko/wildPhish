"""Process-wide singletons: settings, database, job runner."""

from functools import lru_cache

from . import db as db_module
from .config import Settings, get_settings
from .jobs import JobRunner


@lru_cache
def get_db() -> db_module.Database:
    settings = get_settings()
    database = db_module.Database(settings.db_path)
    database.fail_stale_jobs()
    return database


@lru_cache
def get_runner() -> JobRunner:
    return JobRunner(get_db(), get_settings())
