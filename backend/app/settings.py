from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite:///./skillverse.db"
    allowed_origins: str = "http://localhost:3000"
    enable_demo: bool = True
    sarvam_api_key: str = ""
    sarvam_stt_model: str = "saaras:v4"
    sarvam_tts_model: str = "bulbul:v4-flash"
    sarvam_tts_speaker: str | None = None
    sarvam_llm_model: str = "sarvam-105b"
    provider_timeout_seconds: float = Field(18, gt=0, le=60)
    max_audio_size_bytes: int = Field(2_000_000, gt=0, le=8_000_000)
    supabase_url: str = ""
    supabase_publishable_key: str = ""

    def validate_deployment(self) -> None:
        if self.app_env == "production":
            if not self.database_url.startswith(
                ("postgresql://", "postgresql+psycopg://")
            ):
                raise ValueError("Production requires PostgreSQL")
            if not self.sarvam_api_key:
                raise ValueError("Production requires Sarvam configuration")
            if bool(self.supabase_url) != bool(self.supabase_publishable_key):
                raise ValueError("Configure both Supabase settings or leave both unset")
            if not self.enable_demo and not self.supabase_url:
                raise ValueError("Configure Supabase when guest access is disabled")
            if "*" in self.allowed_origins:
                raise ValueError("Production requires explicit allowed origins")
