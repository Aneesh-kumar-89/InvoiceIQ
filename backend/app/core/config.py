"""Environment-based configuration. Nothing secret has a usable default."""
import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", ""))
    jwt_secret: str = field(default_factory=lambda: os.getenv("JWT_SECRET", ""))
    storage_dir: str = field(default_factory=lambda: os.getenv("STORAGE_DIR", "./storage"))
    max_upload_mb: int = field(default_factory=lambda: int(os.getenv("MAX_UPLOAD_MB", "15")))
    ai_provider: str = field(default_factory=lambda: os.getenv("AI_PROVIDER", "none").lower())  # none|anthropic|openai|gemini
    ai_api_key: str = field(default_factory=lambda: os.getenv("AI_API_KEY", ""))
    ai_model: str = field(default_factory=lambda: os.getenv("AI_MODEL", ""))
    ai_base_url: str = field(default_factory=lambda: os.getenv("AI_BASE_URL", ""))
    ai_external_disclosure_ack: bool = field(
        default_factory=lambda: os.getenv("AI_EXTERNAL_DISCLOSURE_ACK", "false").lower() == "true")
    allow_mock_extraction: bool = field(
        default_factory=lambda: os.getenv("ALLOW_MOCK_EXTRACTION", "true").lower() == "true")
    cors_origins: str = field(default_factory=lambda: os.getenv("CORS_ORIGINS", "http://localhost:5173"))


def get_settings() -> Settings:
    return Settings()
