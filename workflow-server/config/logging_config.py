"""
Logging configuration for the workflow server.
"""

import logging


class SuppressStatusLogFilter(logging.Filter):
    """
    Custom filter to suppress access logs for frequently polled endpoints.
    Reduces log noise from status polling.
    """
    def filter(self, record):
        message = str(record.getMessage())
        return (
            "/workflows/status" not in message 
            and "/workflows/sync" not in message
            and "/status/" not in message
        )


def setup_logging() -> logging.Logger:
    """
    Configure logging for the application.
    
    Returns:
        The logger for the main module.
    """
    # Apply the filter to uvicorn access logger
    uvicorn_access_logger = logging.getLogger("uvicorn.access")
    uvicorn_access_logger.addFilter(SuppressStatusLogFilter())
    
    # Suppress urllib3 DEBUG logs (connection pool logs)
    logging.getLogger("urllib3.connectionpool").setLevel(logging.WARNING)
    
    # Configure logging level to DEBUG for our modules
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logging.getLogger("ai_agent").setLevel(logging.DEBUG)
    logging.getLogger("workflow_executor").setLevel(logging.DEBUG)
    logging.getLogger("workflow_scheduler").setLevel(logging.DEBUG)
    
    # Create and return logger for main module
    return logging.getLogger(__name__)


# Create the logger instance
logger = setup_logging()
