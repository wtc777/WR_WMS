from functools import lru_cache
from typing import List

from pydantic import BaseSettings, Field, validator


class Settings(BaseSettings):
    project_name: str = Field("Lightweight WMS", description="Project display name")
    api_v1_str: str = Field("/api", description="Prefix for API routes")
    secret_key: str = Field("super-secret-key", description="JWT secret key")
    access_token_expire_minutes: int = Field(60 * 24, description="Access token lifetime")
    algorithm: str = Field("HS256", description="JWT algorithm")
    database_url: str = Field("sqlite:///./wms.db", description="Database connection URL")
    allowed_hosts: List[str] = Field(default_factory=lambda: ["*"])

    @validator("allowed_hosts", pre=True)
    def assemble_allowed_hosts(cls, v: List[str] | str) -> List[str]:
        if isinstance(v, str):
            return [host.strip() for host in v.split(",") if host]
        return v

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
