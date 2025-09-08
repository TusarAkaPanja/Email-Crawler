"""
Global Whisper model manager for preloading and sharing models across connections.

This module implements a singleton pattern to ensure the Whisper model is loaded
once during application startup and shared across all WebSocket connections.
"""

import asyncio
import logging
import threading
from typing import Optional, Dict, Any
from concurrent.futures import ThreadPoolExecutor

try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    WhisperModel = None

from websocket.whisper_config import get_config, validate_config

logger = logging.getLogger(__name__)


class WhisperModelManager:
    """
    Singleton manager for Whisper models.
    
    This class ensures that the Whisper model is loaded once during application
    startup and shared across all WebSocket connections, eliminating the need
    to load the model for each connection.
    """
    
    _instance: Optional['WhisperModelManager'] = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized'):
            return
        
        self._initialized = True
        self._model: Optional[WhisperModel] = None
        self._model_lock = threading.Lock()
        self._loading = False
        self._load_complete = False
        self._load_error: Optional[Exception] = None
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._config: Optional[Dict[str, Any]] = None
        
        logger.info("WhisperModelManager initialized")
    
    async def initialize(self) -> bool:
        """
        Initialize the Whisper model asynchronously.
        
        Returns:
            True if model loaded successfully, False otherwise
        """
        if self._load_complete:
            return True
        
        if self._loading:
            # Wait for ongoing loading to complete
            while self._loading:
                await asyncio.sleep(0.1)
            return self._load_complete and self._load_error is None
        
        try:
            # Validate configuration
            if not validate_config():
                raise ValueError("Invalid Whisper configuration")
            
            self._config = get_config()
            whisper_config = self._config['whisper']
            
            logger.info(f"Starting Whisper model preloading: {whisper_config['model_size']}")
            
            # Load model in background thread
            self._loading = True
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(self._executor, self._load_model_sync)
            
            if self._load_error:
                logger.error(f"Failed to load Whisper model: {self._load_error}")
                return False
            
            self._load_complete = True
            logger.info("Whisper model preloaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error during model initialization: {str(e)}")
            self._load_error = e
            return False
        finally:
            self._loading = False
    
    async def ensure_model_ready(self, timeout: int = 60) -> bool:
        """
        Ensure the model is ready, loading it if necessary.
        
        Args:
            timeout: Maximum time to wait for model loading
            
        Returns:
            True if model is ready, False if timeout or error
        """
        if self.is_ready():
            return True
        
        # If not loading, start loading
        if not self._loading:
            await self.initialize()
        
        # Wait for loading to complete
        start_time = asyncio.get_event_loop().time()
        while not self.is_ready() and not self._load_error:
            if asyncio.get_event_loop().time() - start_time > timeout:
                logger.error(f"Model loading timeout after {timeout} seconds")
                return False
            await asyncio.sleep(0.5)
        
        return self.is_ready()
    
    def _load_model_sync(self):
        """Load the Whisper model synchronously in a background thread."""
        try:
            with self._model_lock:
                if self._model is not None:
                    return
                
                whisper_config = self._config['whisper']
                logger.info(f"Loading Whisper model: {whisper_config['model_size']}")
                
                self._model = WhisperModel(
                    whisper_config['model_size'],
                    device=whisper_config['device'],
                    compute_type=whisper_config['compute_type']
                )
                
                logger.info("Whisper model loaded successfully")
                
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {str(e)}")
            self._load_error = e
    
    def get_model(self) -> Optional[WhisperModel]:
        """
        Get the loaded Whisper model.
        
        Returns:
            Loaded WhisperModel instance or None if not loaded
        """
        with self._model_lock:
            return self._model
    
    def is_ready(self) -> bool:
        """
        Check if the model is ready for use.
        
        Returns:
            True if model is loaded and ready, False otherwise
        """
        return self._load_complete and self._model is not None and self._load_error is None
    
    def get_config(self) -> Optional[Dict[str, Any]]:
        """
        Get the configuration used for model loading.
        
        Returns:
            Configuration dictionary or None if not initialized
        """
        return self._config
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the model manager.
        
        Returns:
            Status dictionary with loading state and error information
        """
        return {
            'initialized': self._initialized,
            'loading': self._loading,
            'load_complete': self._load_complete,
            'model_ready': self.is_ready(),
            'has_error': self._load_error is not None,
            'error_message': str(self._load_error) if self._load_error else None,
            'config': self._config
        }
    
    def cleanup(self):
        """Cleanup resources."""
        try:
            self._executor.shutdown(wait=True)
            logger.info("WhisperModelManager cleaned up")
        except Exception as e:
            logger.error(f"Error during cleanup: {str(e)}")


# Global instance
model_manager = WhisperModelManager()


async def initialize_whisper_model() -> bool:
    """
    Initialize the global Whisper model.
    
    This function should be called during application startup.
    
    Returns:
        True if model loaded successfully, False otherwise
    """
    return await model_manager.initialize()


async def ensure_whisper_model_ready(timeout: int = 60) -> bool:
    """
    Ensure the global Whisper model is ready.
    
    This function can be called from WebSocket connections to ensure
    the model is loaded before use.
    
    Args:
        timeout: Maximum time to wait for model loading
        
    Returns:
        True if model is ready, False if timeout or error
    """
    return await model_manager.ensure_model_ready(timeout)


def get_whisper_model() -> Optional[WhisperModel]:
    """
    Get the global Whisper model instance.
    
    Returns:
        Loaded WhisperModel instance or None if not ready
    """
    return model_manager.get_model()


def is_whisper_ready() -> bool:
    """
    Check if the Whisper model is ready for use.
    
    Returns:
        True if model is ready, False otherwise
    """
    return model_manager.is_ready()


def get_model_status() -> Dict[str, Any]:
    """
    Get the status of the global Whisper model.
    
    Returns:
        Status dictionary
    """
    return model_manager.get_status()
