from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    AI_API_KEY: str
    AI_BASE_URL: str = "https://api.groq.com/openai/v1"
    AI_MODEL: str

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
