from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    pinecone_api_key: str
    pinecone_environment: str
    pinecone_index_name: str
    anthropic_api_key: str = ""
    youtube_api_key: str = ""
    openai_api_key: str
    frontend_url: str = "http://localhost:3000"
    port: int = 8000
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings():
    return Settings()