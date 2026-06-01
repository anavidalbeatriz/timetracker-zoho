from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", env_file=".env", extra="ignore")

    timelogs_csv_path: Path = Path(__file__).resolve().parents[2] / "Timelogs.csv"
    api_host: str = "127.0.0.1"
    api_port: int = 8010
    cors_origins: list[str] = [
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ]


def get_settings() -> Settings:
    return Settings()
