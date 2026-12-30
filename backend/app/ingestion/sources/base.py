"Interface for direct-source fetchers.

Each source implements fetch() -> writes urls.txt into the class upload dir,
then the same runner.run_class pipeline executes. Phase 1 ships stubs only;
see docs/WEBAPP_PLAN.md §5 for the scheduling upgrade path.
"""

from abc import ABC, abstractmethod
from pathlib import Path


class SourceFetcher(ABC):
    name: str = "base"

    @abstractmethod
    def fetch(self, url_class: str, dest_dir: Path) -> Path:
        """Download URLs for url_class and write dest_dir/'urls.txt'."""
        ...

    def available(self) -> bool:
        """True when required credentials/config are present."""
        return True
