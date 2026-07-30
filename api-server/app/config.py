"""Configuration management using environment variables."""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings


# Get the directory where this config file is located
_CONFIG_DIR = Path(__file__).parent.parent
_ENV_FILE = _CONFIG_DIR / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI Configuration
    openai_api_key: str
    openai_model: str = "gpt-5-mini"  # Default OpenAI model
    openai_temperature: float = 1.0  # Default temperature (1.0 works for all models)
    
    # AI Provider Configuration
    ai_provider: str = "openai"  # "openai" or "openai-compatible"
    ai_base_url: Optional[str] = None
    ai_api_key: Optional[str] = None
    
    # JWT Configuration
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60 * 24  # 24 hours
    
    # Rate Limiting
    rate_limit_requests_per_minute: int = 60
    enable_debug_endpoints: bool = os.getenv("ENABLE_DEBUG_ENDPOINTS", "false").lower() == "true"
    
    # Server Configuration
    # Desktop app should not bind publicly by default.
    # Railway and other cloud platforms set PORT env var and require 0.0.0.0
    host: str = os.getenv("HOST", "127.0.0.1" if not os.getenv("PORT") else "0.0.0.0")
    port: int = int(os.getenv("PORT", "8001"))
    backend_base_url: str = os.getenv("BACKEND_BASE_URL", "http://localhost:8001")  # Backend URL for email confirmation links (configurable for production)

    # CORS (Electron dev server: http://localhost:5173, packaged app: Origin: null)
    cors_allow_origins: str = "http://localhost:5173,http://127.0.0.1:5173,null"
    cors_allow_credentials: bool = False
    
    # Email Configuration (Resend)
    resend_api_key: str
    app_base_url: str = "http://localhost:5173"  # Frontend URL for confirmation links (desktop app)
    web_app_url: Optional[str] = os.getenv("WEB_APP_URL", None)  # Web app URL for email confirmation redirects
    allowed_oauth_redirect_origins: Optional[str] = os.getenv("ALLOWED_OAUTH_REDIRECT_ORIGINS", None)
    email_from_address: str
    email_from_name: str = "ComfyRunner"
    
    # Google OAuth Configuration
    google_oauth_client_id: str
    google_oauth_client_secret: str
    # Note: Google requires HTTP/HTTPS redirect URIs, not custom protocols
    # We use localhost HTTP, then redirect to custom protocol for Electron
    # The redirect URI will be computed as http://localhost:{port}/auth/google/callback

    # YouTube OAuth Configuration
    youtube_oauth_client_id: Optional[str] = None
    youtube_oauth_client_secret: Optional[str] = None
    youtube_oauth_scopes: str = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"
    internal_service_token: Optional[str] = os.getenv("INTERNAL_SERVICE_TOKEN", None)
    
    # Stripe Configuration
    stripe_secret_key: Optional[str] = None
    stripe_webhook_secret: Optional[str] = None
    stripe_publishable_key: Optional[str] = None
    stripe_basic_price_id: Optional[str] = None
    stripe_plus_price_id: Optional[str] = None
    stripe_pro_price_id: Optional[str] = None
    
    # Database Configuration
    # Use DATABASE_URL environment variable (defaults to local PostgreSQL)
    # For Supabase direct connection: postgresql://postgres:[PASSWORD]@db.[PROJECT-REF].supabase.co:5432/postgres?sslmode=require
    # For Supabase connection pooler (recommended): postgresql://postgres:[PASSWORD]@db.[PROJECT-REF].supabase.co:6543/postgres?sslmode=require
    # Note: Direct connection (5432) requires IP allowlist. Pooler (6543) is more reliable.
    # Get your connection string from: Supabase Dashboard > Settings > Database > Connection String
    database_url: str = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/comfyrunner")
    redis_url: Optional[str] = os.getenv("REDIS_URL", None)

    # Deleted account cooldown (prevent re-registration abuse)
    deleted_account_cooldown_days: int = 30
    deleted_identity_pepper: Optional[str] = None  # If unset, derived from JWT_SECRET

    # Feedback: notification email (ComfyRunner domain) for new feedback
    feedback_notification_email: str = os.getenv("FEEDBACK_NOTIFICATION_EMAIL", "feedback@comfyrunner.com")

    class Config:
        env_file = str(_ENV_FILE)
        env_file_encoding = "utf-8"
        case_sensitive = False


settings = Settings()

