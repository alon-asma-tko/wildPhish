"""PhishTank fetcher stub.

Requires PHISHTANK_USERNAME / PHISHTANK_PASSWORD (see .env.example).
PhishTank offers CSV exports of verified phishing URLs.
"""

from pathlib import Path

from .base import SourceFetcher


class PhishTankFetcher(SourceFetcher):
    name = "phishtank"

    def __init__(self, settings):
        self.settings = settings

    def available(self) -> bool:
        return bool(self.settings.phishtank_username and self.settings.phishtank_password)

    def fetch(self, url_class: str, dest_dir: Path) -> Path:
        raise NotImplementedError(
            "PhishTank fetcher not yet implemented. "
            "Set PHISHTANK_USERNAME/PHISHTANK_PASSWORD and implement fetch() "
            "against the PhishTank data feed/API."
        )
