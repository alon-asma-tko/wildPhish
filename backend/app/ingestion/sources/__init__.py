from .abusech import AbuseChFetcher
from .base import SourceFetcher
from .commoncrawl import CommonCrawlFetcher
from .phishtank import PhishTankFetcher

# class -> preferred fetcher (first available wins once implemented)
SOURCE_MAP = {
    "phish": [PhishTankFetcher],
    "malware": [AbuseChFetcher],
    "benign": [CommonCrawlFetcher],
}


def get_fetcher(url_class: str, settings) -> SourceFetcher | None:
    for cls in SOURCE_MAP.get(url_class, []):
        fetcher = cls(settings)
        if fetcher.available():
            return fetcher
    return None
