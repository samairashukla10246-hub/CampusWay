from __future__ import annotations

import os
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CampusWay API"
    environment: str = "development"
    database_url: str = "sqlite:///./campusway.db"
    secret_key: str = "dev-only-insecure-secret-key-change-in-production"
    session_ttl_minutes: int = 480
    admin_bootstrap_username: str = "admin"
    admin_bootstrap_password: str = "change-me-local-admin"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB
    walking_speed_mps: float = 1.25  # 4.5 km/h documented walking pace
    gps_snap_max_meters: float = 200.0
    seed_demo_data: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    if settings.is_production and (
        not settings.secret_key
        or settings.secret_key.startswith("dev-only")
        or len(settings.secret_key) < 32
    ):
        raise RuntimeError(
            "SECRET_KEY must be set to a secure random string (>= 32 chars) in production."
        )
    if settings.is_production and settings.admin_bootstrap_password == "change-me-local-admin":
        raise RuntimeError(
            "ADMIN_BOOTSTRAP_PASSWORD must be changed from the development default in production."
        )
    return settings
