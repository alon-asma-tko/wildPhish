"""Abuse.ch URLhaus fetcher stub.

Requires ABUSECH_AUTH_KEY (see .env.example). URLhaus provides downloadable
CSV dumps of URLs hosting malware.
"""

from pathlib import Path

from .base import SourceFetcher


class AbuseChFetcher(SourceFetcher):
    name = "abusech"

    def __init__(self, settings):
        self.settings = settings

    def available(self) -> bool:
        return bool(self.settings.abusech_auth_key)

    def fetch(self, url_class: str, dest_dir: Path) -> Path:
        raise NotImplementedError(
            "Abuse.ch fetcher not yet implemented. "
            "Set ABUSECH_AUTH_KEY and implement fetch() against the URLhaus API."
        )
