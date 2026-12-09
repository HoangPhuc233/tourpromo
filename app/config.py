from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://tourpromo:tourpromo@localhost:5433/tourpromo"
    # Khoá dùng giữa các service (TourHub gọi /internal/*). Môi trường thật phải đặt riêng.
    internal_api_key: str = "dev-internal-key"
    # Khoá cho nhân viên quản lý chiến dịch (/admin/*). Sẽ thay bằng đăng nhập ở bước sau.
    admin_api_key: str = "dev-admin-key"


@lru_cache
def get_settings() -> Settings:
    return Settings()
