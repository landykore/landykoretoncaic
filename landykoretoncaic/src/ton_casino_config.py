"""
Configuration module - loads environment variables
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""
    
    # Bot configuration
    BOT_TOKEN: str
    ADMIN_IDS: str = ""  # Comma-separated admin user IDs
    
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./casino.db"
    
    # TON Configuration
    TON_API_KEY: Optional[str] = None
    TON_NETWORK: str = "testnet"  # testnet or mainnet
    ESCROW_CONTRACT: Optional[str] = None
    
    # Game Configuration
    MIN_BET: float = 0.1
    MAX_BET: float = 100.0
    HOUSE_EDGE: float = 0.02  # 2%
    
    # Rate Limiting
    RATE_LIMIT_MESSAGES: int = 5
    RATE_LIMIT_SECONDS: int = 10
    
    # Security
    SERVER_SEED: str = "change_me_in_production"  # For provably fair
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()


def get_admin_ids() -> list[int]:
    """Parse admin IDs from comma-separated string"""
    if not settings.ADMIN_IDS:
        return []
    return [int(id.strip()) for id in settings.ADMIN_IDS.split(",") if id.strip()]
