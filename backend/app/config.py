from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / '.env', extra='ignore')
    database_url: str = 'postgresql+psycopg://meal_local:local_dev_only@127.0.0.1:5433/meal_assistant'
    ollama_url: str = 'http://127.0.0.1:11434'
    chat_model: str = 'qwen3:4b-instruct'
    embed_model: str = 'nomic-embed-text:v1.5'
    local_user_id: str = 'local-user'

settings = Settings()
