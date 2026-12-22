from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
# Switches for work that is not finished; names are added with their milestone.
FEATURES: tuple[str, ...] = ()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV, extra="ignore")

    database_url: str = "postgresql+psycopg://trivia:trivia@localhost:5434/soccer"
    cors_origins: str = "http://localhost:3000"
    rate_limit: bool = True
    # Header the host sets to the visitor's address. Empty: use the connection's own address.
    client_ip_header: str = ""
    # Shared with the website's server, which forwards signed-in requests and the visitor address.
    proxy_secret: str = ""
    # sent to Wikimedia when fetching a photo; empty: no photo is fetched
    wikimedia_contact: str = ""
    features: str = ""  # names from FEATURES, or "everything"

    @field_validator("database_url")
    @classmethod
    def _psycopg_driver(cls, v: str) -> str:
        # Hosts such as Render supply plain postgresql:// (or legacy postgres://).
        for prefix in ("postgresql://", "postgres://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix) :]
        return v

    def enabled(self, feature: str) -> bool:
        names = [f.strip() for f in self.features.split(",")]
        return feature in names or "everything" in names

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
