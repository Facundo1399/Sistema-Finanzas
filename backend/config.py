from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, SecretStr, EmailStr


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: SecretStr = Field(..., min_length=32)
    DUMMY_PASSWORD_HASH: str

    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    ADMIN_NOMBRE: str | None = None
    ADMIN_APELLIDO: str | None = None
    ADMIN_EMAIL: EmailStr | None = None
    ADMIN_PASSWORD: SecretStr | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )


settings = Settings()