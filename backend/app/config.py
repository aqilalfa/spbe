"""
Configuration Management
Environment-based settings using Pydantic
"""

from pydantic_settings import BaseSettings
from typing import Optional, List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Application
    APP_NAME: str = "SPBE Knowledge Assistant"
    APP_VERSION: str = "2.0.0"
    APP_DESCRIPTION: str = "Asisten Regulasi Sistem Pemerintahan Berbasis Elektronik Indonesia"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 5000
    RELOAD: bool = False
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:3001,http://localhost:5173,http://localhost:8080"
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: str = "*"
    CORS_ALLOW_HEADERS: str = "*"
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins string to list"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
    
    @property
    def cors_allow_methods_list(self) -> List[str]:
        """Parse CORS methods string to list"""
        if self.CORS_ALLOW_METHODS == "*":
            return ["*"]
        return [method.strip() for method in self.CORS_ALLOW_METHODS.split(",")]
    
    @property
    def cors_allow_headers_list(self) -> List[str]:
        """Parse CORS headers string to list"""
        if self.CORS_ALLOW_HEADERS == "*":
            return ["*"]
        return [header.strip() for header in self.CORS_ALLOW_HEADERS.split(",")]
    
    # MongoDB
    # Default: Connect to Docker MongoDB (if using docker-compose) or local MongoDB
    MONGODB_URL: str = "mongodb://admin:adminpassword@localhost:27017"
    MONGODB_DB_NAME: str = "yellme_db"
    MONGODB_MIN_POOL_SIZE: int = 10
    MONGODB_MAX_POOL_SIZE: int = 100
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None
    
    # ChromaDB
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    CHROMA_COLLECTION_NAME: str = "spbe_regulations"
    
    # Groq API Settings
    GROQ_API_KEY: str = ""  # Set via .env file: GROQ_API_KEY=your-groq-api-key
    GROQ_MODEL: str = "llama-3.3-70b-versatile"  # Updated: 3.1 decommissioned, using 3.3
    GROQ_MAX_TOKENS: int = 2048
    GROQ_TEMPERATURE: float = 0.7
    GROQ_TOP_P: float = 0.95
    
    # OpenAI API Settings
    OPENAI_API_KEY: str = ""  # Set via .env file: OPENAI_API_KEY=your-openai-api-key
    OPENAI_MODEL: str = "gpt-4o"  # Default OpenAI model
    OPENAI_MAX_TOKENS: int = 2048
    OPENAI_TEMPERATURE: float = 0.7
    OPENAI_TOP_P: float = 0.95
    
    # LLM Provider Selection
    LLM_PROVIDER: str = "groq"  # Options: "groq" or "openai" - set via .env: LLM_PROVIDER=openai
    
    # LLM Settings (fallback/local)
    LLM_MODEL_PATH: str = "./models"
    LLM_DEFAULT_MODEL: str = "llama-2-7b-chat"
    LLM_MAX_TOKENS: int = 2048
    LLM_TEMPERATURE: float = 0.7
    LLM_TOP_P: float = 0.95
    
    # RAG Settings
    # UPDATED: Larger chunks for legal documents to preserve complete Pasal/Ayat context
    RAG_CHUNK_SIZE: int = 1024  # Was 512 - doubled for legal document context
    RAG_CHUNK_OVERLAP: int = 200  # Was 50 - increased for better continuity
    RAG_TOP_K: int = 15  # Further increased for better recall on short queries
    RAG_SIMILARITY_THRESHOLD: float = 0.2  # Further lowered - trust keyword boosting for precision
    # Agentic pipeline removed - now using simple 4-agent modular pipeline
    USE_AGENTIC_PIPELINE: bool = False  # DISABLED - using direct 4-agent pipeline
    
    # Embedding (UPDATED: Using multilingual model for Indonesian support)
    # Old: "sentence-transformers/all-MiniLM-L6-v2" (English only)
    # New: "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2" (50+ languages including Indonesian)
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    EMBEDDING_DIMENSION: int = 384
    
    # File Upload
    MAX_UPLOAD_SIZE: int = 104857600  # 100MB in bytes
    ALLOWED_EXTENSIONS: str = "pdf,docx,doc,txt,md,html,json,csv"
    UPLOAD_DIR: str = "./uploads"
    
    @property
    def allowed_extensions_list(self) -> List[str]:
        """Parse allowed extensions string to list"""
        return [ext.strip() for ext in self.ALLOWED_EXTENSIONS.split(",")]
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "./logs/yellme.log"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60  # seconds
    
    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MAX_CONNECTIONS: int = 1000
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields from environment (e.g., deprecated AGENTIC_ENABLED_AGENTS)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Global settings instance
settings = get_settings()
