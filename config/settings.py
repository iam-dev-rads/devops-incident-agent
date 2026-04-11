from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    """
    Application settings and configuration.
    Loads variables from .env file and validates them using Pydantic.
    """
    
    # Poe API Configuration
    poe_api_key: str
    
    # Tavily Search Configuration
    tavily_api_key: str
    
    # Agent Configuration
    max_agent_steps: int = 10
    agent_timeout_seconds: int = 120
    
    # ChromaDB Configuration
    chroma_persist_directory: str
    chroma_collection_name: str
    
    # Logging Configuration
    log_level: str = "INFO"
    log_output_directory: str
    
    # Model Configuration
    llm_model_name: str
    embedding_model_name: str
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )


@lru_cache
def get_settings() -> Settings:
    """
    Create and cache a settings object.
    
    Returns:
        Settings: The validated application settings.
    """
    return Settings()


# Export a single settings object
settings = get_settings()
