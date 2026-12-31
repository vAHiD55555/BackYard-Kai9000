"""
BackYard Configuration Management
Loads from environment variables with secure defaults.
"""
import os
from pathlib import Path
from typing import Optional

class Config:
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = int(os.environ.get("PORT", "8090"))
    
    # Data persistence - Use production database path
    DATA_DIR: Path = Path(os.environ.get("BACKYARD_DATA_DIR", "/root/var")).resolve()
    DB_PATH: Path = DATA_DIR / "backyard.sqlite3"
    
    # Auth Tokens (MUST be set via environment)
    BACKYARD_ADMIN_TOKEN: Optional[str] = os.environ.get("BACKYARD_ADMIN_TOKEN")
    KAI_API_TOKEN: Optional[str] = os.environ.get("KAI_API_TOKEN")
    MARKET_DATA_TOKEN: Optional[str] = os.environ.get("MARKET_DATA_TOKEN")
    GEMINI_API_KEY: Optional[str] = os.environ.get("GEMINI_API_KEY")
    
    # Trading parameters
    INITIAL_BALANCE: float = 100.0
    MAX_DAILY_DRAWDOWN_PCT: float = 4.0
    QUOTE_TTL_SECONDS: int = 45
    
    # MCP
    MCP_ENABLED: bool = True
    MCP_PATH: str = "/mcp"
    
    @classmethod
    def validate(cls) -> bool:
        """Validate required tokens are present."""
        required = ["BACKYARD_ADMIN_TOKEN", "KAI_API_TOKEN", "MARKET_DATA_TOKEN"]
        missing = [k for k in required if not getattr(cls, k)]
        if missing:
            print(f"⚠️  Missing required env vars: {', '.join(missing)}")
            return False
        return True
    
    @classmethod
    def ensure_dirs(cls):
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)

config = Config()
