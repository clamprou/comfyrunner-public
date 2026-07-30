"""Simple script to run the FastAPI server."""
import os
import uvicorn
from app.config import settings

if __name__ == "__main__":
    # Disable reload in production (Railway sets PORT, which indicates production)
    is_production = bool(os.getenv("PORT")) or os.getenv("RAILWAY_ENVIRONMENT") == "production"
    reload_enabled = os.getenv("UVICORN_RELOAD", "0" if is_production else "1") == "1"
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=reload_enabled
    )

