from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    APP_NAME: str = 'Veh Emergency Platform'
    APP_ENV: str = 'development'
    SECRET_KEY: str = 'secret'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    DATABASE_URL: str = 'postgresql+psycopg2://postgres:postgres@localhost:5432/veh_emergency'
    UPLOAD_DIR: str = 'storage'
    PLATFORM_COMMISSION_PERCENT: float = 10.0


settings = Settings()
