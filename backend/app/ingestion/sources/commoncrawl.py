"""Common Crawl fetcher stub (benign URL baseline).

Common Crawl's columnar index lets you pull random recent URLs without auth.
"""

from pathlib import Path

from .base import SourceFetcher


class CommonCrawlFetcher(SourceFetcher):
    name = "commoncrawl"

    def __init__(self, settings):
        self.settings = settings

    def available(self) -> bool:
        return True  # no credentials required

    def fetch(self, url_class: str, dest_dir: Path) -> Path:
        raise NotImplementedError(
            "Common Crawl fetcher not yet implemented. "
            "Implement fetch() against the CC-MAIN index API for benign URLs."
        )
