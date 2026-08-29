from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Viva Reviewer API"
    storage_path: str = "storage"
    max_upload_bytes: int = 25 * 1024 * 1024
    max_documents_per_request: int = 10
    max_github_files: int = 200
    max_github_download_bytes: int = 100 * 1024 * 1024
    allowed_extensions: str = ".pdf,.docx,.pptx,.txt,.md"
    llm_provider_order: str = "openrouter,gemini,ollama,groq"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    groq_model: str = "openai/gpt-oss-120b"
    groq_api_key: str | None = Field(default=None, validation_alias=AliasChoices("GROQ_API_KEY", "GROQ_API"))
    openrouter_model: str = "z-ai/glm-5.2:free"
    openrouter_api_key: str | None = Field(default=None, validation_alias=AliasChoices("OPENROUTER_API_KEY", "OPENROUTER_API"))
    gemini_model: str = "gemini-3.6-flash"
    gemini_api_key: str | None = Field(default=None, validation_alias=AliasChoices("GEMINI_API_KEY", "GEMINI_API"))
    elevenlabs_api_key: str | None = None
    elevenlabs_voice_id: str | None = None
    elevenlabs_model_id: str = "eleven_v3"
    elevenlabs_stt_model_id: str = "scribe_v2"
    max_audio_bytes: int = 25 * 1024 * 1024
    openvoice_base_url: str | None = None
    github_timeout_seconds: float = 30.0
    auth_email: str | None = None
    auth_password: str | None = None
    jwt_secret: str = "change-this-development-secret"
    jwt_expire_minutes: int = 480

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def allowed_suffixes(self) -> set[str]:
        return {suffix.strip().lower() for suffix in self.allowed_extensions.split(",")}


@lru_cache
def get_settings() -> Settings:
    return Settings()
