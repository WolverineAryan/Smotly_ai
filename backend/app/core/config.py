import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

class Settings:
    """Smotly.ai Application Settings"""
    
    # Project Info
    PROJECT_NAME: str = "Smotly.ai"
    VERSION: str = "0.1.0"
    DESCRIPTION: str = "AI-Powered LaTeX Report Generator"
    API_V1_STR: str = "/api/v1"
    
    # ============================================
    # Security
    # ============================================
    SECRET_KEY: str = os.getenv("SECRET_KEY", "smotly-dev-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30  # 30 days
    
    # ============================================
    # Database
    # ============================================
    POSTGRES_SERVER: str = os.getenv("POSTGRES_SERVER", "localhost")
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "smotly")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "smotly123")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "smotly")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./smotly.db")
    
    # ============================================
    # Redis (Optional)
    # ============================================
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # ============================================
    # S3 / MinIO Storage (Optional)
    # ============================================
    S3_ENDPOINT_URL: str = os.getenv("S3_ENDPOINT_URL", "http://localhost:9000")
    S3_ACCESS_KEY: str = os.getenv("S3_ACCESS_KEY", "minioadmin")
    S3_SECRET_KEY: str = os.getenv("S3_SECRET_KEY", "minioadmin")
    S3_BUCKET_NAME: str = os.getenv("S3_BUCKET_NAME", "smotly-files")
    
    # ============================================
    # AI Configuration
    # ============================================
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "groq")
    AI_MODEL: str = os.getenv("AI_MODEL", "llama-3.3-70b-versatile")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    
    # ============================================
    # CORS
    # ============================================
    CORS_ORIGINS: list = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    
    # ============================================
    # Properties
    # ============================================
    @property
    def async_database_url(self) -> str:
        """Return the async database URL"""
        return self.DATABASE_URL
    
    @property
    def sync_database_url(self) -> str:
        """Return the sync database URL (for Alembic)"""
        if self.DATABASE_URL.startswith("sqlite"):
            return self.DATABASE_URL.replace("+aiosqlite", "")
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}/{self.POSTGRES_DB}"


# Create global settings instance
settings = Settings()