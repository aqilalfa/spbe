"""
Diagnostic server startup script
Run with: python start_server.py
"""
import sys
import logging
from app.config import settings
from app.main import app

# Set up detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

if __name__ == "__main__":
    import uvicorn
    
    logger.info("=" * 70)
    logger.info("Starting server with diagnostic logging")
    logger.info(f"Host: {settings.HOST}")
    logger.info(f"Port: {settings.PORT}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug: {settings.DEBUG}")
    logger.info(f"Agentic Pipeline: {settings.USE_AGENTIC_PIPELINE}")
    logger.info(f"Enabled Agents: {settings.agentic_enabled_agents}")
    logger.info("=" * 70)
    
    try:
        uvicorn.run(
            "app.main:app",
            host=settings.HOST,
            port=settings.PORT,
            reload=settings.RELOAD,
            log_level="debug",
            access_log=True
        )
    except Exception as e:
        logger.error(f"Failed to start server: {e}", exc_info=True)
        sys.exit(1)



