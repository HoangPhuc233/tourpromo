from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_INTERNAL_KEY = "dev-internal-key"
DEV_ADMIN_KEY = "dev-admin-key"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    environment: Literal["development", "production"] = "development"
    database_url: str = "postgresql+psycopg://tourpromo:tourpromo@localhost:5433/tourpromo"
    # Khoá dùng giữa các service (TourHub gọi /internal/*). Môi trường thật phải đặt riêng.
    internal_api_key: str = Field(
        DEV_INTERNAL_KEY, validation_alias=AliasChoices("INTERNAL_API_KEY", "PROMO_INTERNAL_KEY")
    )
    # Khoá cho nhân viên quản lý chiến dịch (/admin/*).
    admin_api_key: str = DEV_ADMIN_KEY
    # Bật báo lỗi qua Sentry khi có DSN (để trống thì tắt).
    sentry_dsn: str | None = None

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, url: str) -> str:
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix) :]
        return url

    @model_validator(mode="after")
    def no_dev_keys_in_production(self) -> "Settings":
        if self.environment == "production":
            for name, value, dev in (
                ("INTERNAL_API_KEY", self.internal_api_key, DEV_INTERNAL_KEY),
                ("ADMIN_API_KEY", self.admin_api_key, DEV_ADMIN_KEY),
            ):
                if value == dev or len(value) < 16:
                    raise ValueError(f"Production cần {name} riêng, dài ít nhất 16 ký tự")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
