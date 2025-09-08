import logging
import threading
from django.apps import AppConfig

logger = logging.getLogger(__name__)


class WebsocketConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'websocket'
    
    def ready(self):
        """Initialize the app and preload Whisper model."""
        try:
            # Only preload when explicitly requested
            from websocket.whisper_config import PRELOAD_WHISPER_MODEL
            if PRELOAD_WHISPER_MODEL:
                logger.info("Starting Whisper model preloading in background thread...")
                # Start preloading in a background thread to avoid blocking Django startup
                thread = threading.Thread(target=self._preload_whisper_model_sync, daemon=True)
                thread.start()
        except Exception as e:
            logger.error(f"Error in WebsocketConfig.ready: {str(e)}")
    
    def _preload_whisper_model_sync(self):
        """Preload the Whisper model synchronously in a background thread."""
        try:
            import asyncio
            from websocket.model_manager import initialize_whisper_model
            
            # Create a new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                success = loop.run_until_complete(initialize_whisper_model())
                if success:
                    logger.info("Whisper model preloaded successfully during app startup")
                else:
                    logger.warning("Failed to preload Whisper model during app startup")
            finally:
                loop.close()
                
        except Exception as e:
            logger.error(f"Error preloading Whisper model: {str(e)}")
