from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///pasto.db"
    oidc_issuer: str = "https://identity.localhost"
    oidc_client_id: str = "pasto-app"
    oidc_verify_ssl: bool = False
    log_level: str = "INFO"

    # OpenRouter configurations
    openrouter_api_key: str | None = None
    openrouter_model: str = "google/gemma-4-31b-it:free"

    # S3 Object Storage (Garage) configuration
    s3_endpoint_url: str = "http://localhost:3900"
    s3_access_key_id: str = "pasto-key"
    s3_secret_access_key: str = "pasto-key"
    s3_bucket_name: str = "pasto-images"
    s3_region: str = "garage"

    # Image Transcoding Flags
    enable_avif_transcoding: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
