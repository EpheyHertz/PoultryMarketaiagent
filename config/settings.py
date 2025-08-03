"""
Application settings and configuration
"""
import os
from typing import Optional
from pydantic import validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application settings
    app_name: str = "Poultry Market AI Agent System"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Server settings
    host: str = "0.0.0.0"
    port: int = 5000
    
    # Database settings
    database_url: str = ""
    
    # API Keys
    gemini_api_key: str = ""
    huggingface_api_key: str = ""
    tavily_api_key: str = ""
    
    # Email settings
    smtp_email: str = ""
    smtp_password: str = ""
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    
    # LangGraph settings
    langchain_api_key: Optional[str] = None
    langchain_project: Optional[str] = None
    
    # ChromaDB settings
    chromadb_path: str = "./chromadb_storage"
    
    # Scheduler settings
    timezone: str = "UTC"
    daily_email_hour: int = 6  # 9 AM EAT = 6 AM UTC
    weekly_email_day: int = 0  # Monday
    
    # Content settings
    max_email_content_length: int = 5000
    max_search_results: int = 10
    embedding_dimension: int = 384
    
    # Rate limiting
    email_batch_size: int = 5
    email_batch_delay: int = 2  # seconds
    api_rate_limit: int = 100  # requests per minute
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    # Security
    secret_key: str = "your-secret-key-here"
    allowed_hosts: list = ["*"]
    
    @validator("database_url", pre=True)
    def validate_database_url(cls, v):
        if not v:
            v = os.getenv("DATABASE_URL", "")
        
        # Convert postgres:// to postgresql:// for SQLAlchemy compatibility
        if v.startswith("postgres://"):
            v = v.replace("postgres://", "postgresql://", 1)
        
        return v
    
    @validator("gemini_api_key", pre=True)
    def validate_gemini_api_key(cls, v):
        if not v:
            v = os.getenv("GEMINI_API_KEY", "")
        return v
    
    @validator("huggingface_api_key", pre=True)
    def validate_huggingface_api_key(cls, v):
        if not v:
            v = os.getenv("HUGGINGFACE_API_KEY", "")
        return v
    
    @validator("tavily_api_key", pre=True)
    def validate_tavily_api_key(cls, v):
        if not v:
            v = os.getenv("TAVILY_API_KEY", "")
        return v
    
    @validator("smtp_email", pre=True)
    def validate_smtp_email(cls, v):
        if not v:
            v = os.getenv("SMTP_EMAIL", "")
        return v
    
    @validator("smtp_password", pre=True)
    def validate_smtp_password(cls, v):
        if not v:
            v = os.getenv("SMTP_PASSWORD", "")
        return v
    
    @validator("secret_key", pre=True)
    def validate_secret_key(cls, v):
        if v == "your-secret-key-here":
            # Try to get from environment
            env_key = os.getenv("SECRET_KEY")
            if env_key:
                return env_key
            
            # Generate a random key for development
            import secrets
            return secrets.token_urlsafe(32)
        return v
    
    @validator("debug", pre=True)
    def validate_debug(cls, v):
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return bool(v)
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment"""
        env = os.getenv("ENVIRONMENT", "development").lower()
        return env in ("production", "prod")
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return not self.is_production
    
    @property
    def async_database_url(self) -> str:
        """Get async database URL for SQLAlchemy async engine"""
        if not self.database_url:
            return ""
        
        # Convert to async URL if needed
        if "postgresql://" in self.database_url:
            return self.database_url.replace("postgresql://", "postgresql+asyncpg://")
        
        return self.database_url
    
    @property
    def email_config(self) -> dict:
        """Get email configuration"""
        return {
            "smtp_server": self.smtp_server,
            "smtp_port": self.smtp_port,
            "email": self.smtp_email,
            "password": self.smtp_password,
            "use_tls": True
        }
    
    @property
    def ai_config(self) -> dict:
        """Get AI service configuration"""
        return {
            "gemini_api_key": self.gemini_api_key,
            "huggingface_api_key": self.huggingface_api_key,
            "tavily_api_key": self.tavily_api_key,
            "embedding_dimension": self.embedding_dimension,
            "max_search_results": self.max_search_results
        }
    
    @property
    def scheduler_config(self) -> dict:
        """Get scheduler configuration"""
        return {
            "timezone": self.timezone,
            "daily_email_hour": self.daily_email_hour,
            "weekly_email_day": self.weekly_email_day,
            "email_batch_size": self.email_batch_size,
            "email_batch_delay": self.email_batch_delay
        }
    
    def get_cors_origins(self) -> list:
        """Get CORS allowed origins"""
        if self.is_development:
            return [
                "http://localhost:3000",
                "http://localhost:5000",
                "http://127.0.0.1:3000",
                "http://127.0.0.1:5000"
            ]
        else:
            # In production, get from environment or use specific domains
            origins = os.getenv("CORS_ORIGINS", "").split(",")
            return [origin.strip() for origin in origins if origin.strip()]
    
    def validate_required_settings(self) -> list:
        """Validate that required settings are present"""
        missing = []
        
        required_settings = [
            ("database_url", "Database URL is required"),
            ("gemini_api_key", "Gemini API key is required for AI functionality"),
            ("smtp_email", "SMTP email is required for sending emails"),
            ("smtp_password", "SMTP password is required for sending emails")
        ]
        
        for setting_name, error_message in required_settings:
            value = getattr(self, setting_name)
            if not value or value == "":
                missing.append(error_message)
        
        return missing
    
    def get_environment_info(self) -> dict:
        """Get environment information for debugging"""
        return {
            "app_name": self.app_name,
            "app_version": self.app_version,
            "environment": "production" if self.is_production else "development",
            "debug": self.debug,
            "host": self.host,
            "port": self.port,
            "timezone": self.timezone,
            "log_level": self.log_level,
            "chromadb_path": self.chromadb_path,
            "has_database_url": bool(self.database_url),
            "has_gemini_key": bool(self.gemini_api_key),
            "has_hf_key": bool(self.huggingface_api_key),
            "has_tavily_key": bool(self.tavily_api_key),
            "has_smtp_config": bool(self.smtp_email and self.smtp_password)
        }
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        
        # Field aliases for environment variables
        fields = {
            "database_url": {"env": "DATABASE_URL"},
            "gemini_api_key": {"env": "GEMINI_API_KEY"},
            "huggingface_api_key": {"env": "HUGGINGFACE_API_KEY"},
            "tavily_api_key": {"env": "TAVILY_API_KEY"},
            "smtp_email": {"env": "SMTP_EMAIL"},
            "smtp_password": {"env": "SMTP_PASSWORD"},
            "secret_key": {"env": "SECRET_KEY"},
            "langchain_api_key": {"env": "LANGCHAIN_API_KEY"},
            "langchain_project": {"env": "LANGCHAIN_PROJECT"}
        }

# Global settings instance
settings = Settings()

def get_settings() -> Settings:
    """Get application settings"""
    return settings

def reload_settings():
    """Reload settings from environment"""
    global settings
    settings = Settings()
    return settings

def check_configuration() -> dict:
    """Check configuration completeness"""
    missing_required = settings.validate_required_settings()
    
    return {
        "valid": len(missing_required) == 0,
        "missing_required": missing_required,
        "environment_info": settings.get_environment_info(),
        "warnings": _get_configuration_warnings()
    }

def _get_configuration_warnings() -> list:
    """Get configuration warnings"""
    warnings = []
    
    # Check for optional but recommended settings
    if not settings.huggingface_api_key:
        warnings.append("Hugging Face API key not set - embeddings will use fallback method")
    
    if not settings.tavily_api_key:
        warnings.append("Tavily API key not set - web search will use fallback method")
    
    if settings.secret_key == "your-secret-key-here":
        warnings.append("Using default secret key - set SECRET_KEY environment variable")
    
    if settings.is_production and settings.debug:
        warnings.append("Debug mode enabled in production environment")
    
    return warnings

# Export settings for easy import
__all__ = ["Settings", "settings", "get_settings", "reload_settings", "check_configuration"]
