from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Secrets (see .env.example — never commit real values)
    ipinfo_token: str = ""
    phishtank_username: str = ""
    phishtank_password: str = ""
    abusech_auth_key: str = ""

    # Storage
    data_dir: Path = BASE_DIR / "data"

    # Pipeline tuning
    dns_timeout_seconds: float = 5.0
    whois_timeout_seconds: int = 30
    lookup_delay_seconds: float = 0.5
    max_upload_mb: int = 50

    # HTTP
    cors_origins: str = "http://localhost:5173"

    # Valid URL classes — single source of truth for uploads & pipeline
    url_classes: tuple[str, ...] = ("benign", "malware", "phish")

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def seed_dir(self) -> Path:
        return BASE_DIR / "seed"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "app.db"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def class_dir(self, url_class: str, kind: str) -> Path:
        """kind: 'uploads', 'processed', or 'seed'. Caller must validate url_class first."""
        if kind == "seed":
            return self.seed_dir / url_class
        return (self.uploads_dir if kind == "uploads" else self.processed_dir) / url_class

    def source_urls_path(self, url_class: str) -> Path | None:
        """Uploaded urls.txt wins; falls back to the bundled seed file."""
        upload = self.class_dir(url_class, "uploads") / "urls.txt"
        if upload.exists():
            return upload
        seed = self.class_dir(url_class, "seed") / "urls.txt"
        return seed if seed.exists() else None


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    (settings.uploads_dir).mkdir(parents=True, exist_ok=True)
    (settings.processed_dir).mkdir(parents=True, exist_ok=True)
    for c in settings.url_classes:
        settings.class_dir(c, "uploads").mkdir(parents=True, exist_ok=True)
        settings.class_dir(c, "processed").mkdir(parents=True, exist_ok=True)
    return settings
