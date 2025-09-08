"""
Configuration settings for the Whisper transcription service.

This module contains configurable parameters for audio processing,
transcription quality, and performance optimization.
"""

import os
from typing import Dict, Any

# Whisper model configuration
WHISPER_MODEL_SIZE = os.getenv('WHISPER_MODEL_SIZE', 'medium')  # tiny, base, small, medium, large (changed default to base for faster loading)
WHISPER_DEVICE = os.getenv('WHISPER_DEVICE', 'auto')  # cpu, cuda, auto (changed default to auto for GPU detection)
WHISPER_COMPUTE_TYPE = os.getenv('WHISPER_COMPUTE_TYPE', 'int8')  # int8, float16, float32

# Audio processing configuration
AUDIO_SAMPLE_RATE = int(os.getenv('AUDIO_SAMPLE_RATE', '16000'))
AUDIO_CHANNELS = int(os.getenv('AUDIO_CHANNELS', '1'))
AUDIO_SAMPLE_WIDTH = int(os.getenv('AUDIO_SAMPLE_WIDTH', '2'))  # 2 bytes = 16-bit
AUDIO_CHUNK_DURATION_MS = int(os.getenv('AUDIO_CHUNK_DURATION_MS', '300'))  # 300ms chunks

# Transcription configuration
MIN_CHUNKS_FOR_TRANSCRIPTION = int(os.getenv('MIN_CHUNKS_FOR_TRANSCRIPTION', '3'))
MAX_CHUNK_BUFFER = int(os.getenv('MAX_CHUNK_BUFFER', '10'))
TRANSCRIPTION_BEAM_SIZE = int(os.getenv('TRANSCRIPTION_BEAM_SIZE', '5'))
TRANSCRIPTION_LANGUAGE = os.getenv('TRANSCRIPTION_LANGUAGE', 'en')

# VAD (Voice Activity Detection) configuration
VAD_FILTER_ENABLED = os.getenv('VAD_FILTER_ENABLED', 'true').lower() == 'true'
VAD_MIN_SILENCE_DURATION_MS = int(os.getenv('VAD_MIN_SILENCE_DURATION_MS', '500'))

# Performance configuration
MAX_WORKERS = int(os.getenv('WHISPER_MAX_WORKERS', '4'))
MODEL_LOAD_TIMEOUT = int(os.getenv('MODEL_LOAD_TIMEOUT', '30'))  # seconds
PRELOAD_WHISPER_MODEL = os.getenv('PRELOAD_WHISPER_MODEL', 'true').lower() == 'true'  # Preload model on startup

# Audio transmission configuration
AUDIO_COMPRESSION_ENABLED = os.getenv('AUDIO_COMPRESSION_ENABLED', 'true').lower() == 'true'  # Enable gzip compression
AUDIO_CHUNK_SIZE_LIMIT = int(os.getenv('AUDIO_CHUNK_SIZE_LIMIT', '10485760'))  # 10MB limit for Base64 chunks
BASE64_ENCODING_ENABLED = os.getenv('BASE64_ENCODING_ENABLED', 'true').lower() == 'true'  # Enable Base64 encoding

# Error handling and retry configuration
MAX_RETRY_ATTEMPTS = int(os.getenv('MAX_RETRY_ATTEMPTS', '3'))
RETRY_DELAY_SECONDS = float(os.getenv('RETRY_DELAY_SECONDS', '1.0'))

# Logging configuration
LOG_LEVEL = os.getenv('WHISPER_LOG_LEVEL', 'INFO')
LOG_TRANSCRIPTION_DETAILS = os.getenv('LOG_TRANSCRIPTION_DETAILS', 'false').lower() == 'true'

# Session management
SESSION_TIMEOUT_SECONDS = int(os.getenv('SESSION_TIMEOUT_SECONDS', '300'))  # 5 minutes
MAX_CONCURRENT_SESSIONS = int(os.getenv('MAX_CONCURRENT_SESSIONS', '10'))

# Audio format support
SUPPORTED_AUDIO_FORMATS = {
    'wav': {
        'mime_type': 'audio/wav',
        'extension': '.wav',
        'supported': True
    },
    'mp3': {
        'mime_type': 'audio/mpeg',
        'extension': '.mp3',
        'supported': False  # Requires additional libraries
    },
    'ogg': {
        'mime_type': 'audio/ogg',
        'extension': '.ogg',
        'supported': False  # Requires additional libraries
    }
}

# Default configuration dictionary
DEFAULT_CONFIG = {
    'whisper': {
        'model_size': WHISPER_MODEL_SIZE,
        'device': WHISPER_DEVICE,
        'compute_type': WHISPER_COMPUTE_TYPE,
        'beam_size': TRANSCRIPTION_BEAM_SIZE,
        'language': TRANSCRIPTION_LANGUAGE,
        'vad_filter': VAD_FILTER_ENABLED,
        'vad_parameters': {
            'min_silence_duration_ms': VAD_MIN_SILENCE_DURATION_MS
        }
    },
    'audio': {
        'sample_rate': AUDIO_SAMPLE_RATE,
        'channels': AUDIO_CHANNELS,
        'sample_width': AUDIO_SAMPLE_WIDTH,
        'chunk_duration_ms': AUDIO_CHUNK_DURATION_MS,
        'supported_formats': SUPPORTED_AUDIO_FORMATS
    },
    'transcription': {
        'min_chunks': MIN_CHUNKS_FOR_TRANSCRIPTION,
        'max_buffer': MAX_CHUNK_BUFFER,
        'max_workers': MAX_WORKERS,
        'timeout': MODEL_LOAD_TIMEOUT
    },
    'session': {
        'timeout_seconds': SESSION_TIMEOUT_SECONDS,
        'max_concurrent': MAX_CONCURRENT_SESSIONS
    },
    'error_handling': {
        'max_retries': MAX_RETRY_ATTEMPTS,
        'retry_delay': RETRY_DELAY_SECONDS
    },
    'logging': {
        'level': LOG_LEVEL,
        'transcription_details': LOG_TRANSCRIPTION_DETAILS
    },
    'transmission': {
        'base64_encoding': BASE64_ENCODING_ENABLED,
        'compression_enabled': AUDIO_COMPRESSION_ENABLED,
        'chunk_size_limit': AUDIO_CHUNK_SIZE_LIMIT
    }
}


def get_config() -> Dict[str, Any]:
    """Get the current configuration."""
    return DEFAULT_CONFIG.copy()


def get_whisper_config() -> Dict[str, Any]:
    """Get Whisper-specific configuration."""
    return DEFAULT_CONFIG['whisper'].copy()


def get_audio_config() -> Dict[str, Any]:
    """Get audio processing configuration."""
    return DEFAULT_CONFIG['audio'].copy()


def get_transcription_config() -> Dict[str, Any]:
    """Get transcription configuration."""
    return DEFAULT_CONFIG['transcription'].copy()


def get_session_config() -> Dict[str, Any]:
    """Get session management configuration."""
    return DEFAULT_CONFIG['session'].copy()


def get_transmission_config() -> Dict[str, Any]:
    """Get audio transmission configuration."""
    return DEFAULT_CONFIG['transmission'].copy()


def is_audio_format_supported(format_name: str) -> bool:
    """Check if an audio format is supported."""
    format_name = format_name.lower()
    return format_name in SUPPORTED_AUDIO_FORMATS and SUPPORTED_AUDIO_FORMATS[format_name]['supported']


def get_supported_formats() -> list:
    """Get list of supported audio formats."""
    return [fmt for fmt, config in SUPPORTED_AUDIO_FORMATS.items() if config['supported']]


def validate_config() -> bool:
    """Validate the current configuration."""
    try:
        # Validate Whisper model size
        valid_model_sizes = ['tiny', 'base', 'small', 'medium', 'large']
        if WHISPER_MODEL_SIZE not in valid_model_sizes:
            raise ValueError(f"Invalid Whisper model size: {WHISPER_MODEL_SIZE}")
        
        # Validate device
        valid_devices = ['cpu', 'cuda', 'auto']
        if WHISPER_DEVICE not in valid_devices:
            raise ValueError(f"Invalid device: {WHISPER_DEVICE}")
        
        # Validate compute type
        valid_compute_types = ['int8', 'float16', 'float32']
        if WHISPER_COMPUTE_TYPE not in valid_compute_types:
            raise ValueError(f"Invalid compute type: {WHISPER_COMPUTE_TYPE}")
        
        # Validate audio parameters
        if AUDIO_SAMPLE_RATE <= 0:
            raise ValueError(f"Invalid sample rate: {AUDIO_SAMPLE_RATE}")
        
        if AUDIO_CHANNELS <= 0:
            raise ValueError(f"Invalid channel count: {AUDIO_CHANNELS}")
        
        if AUDIO_SAMPLE_WIDTH <= 0:
            raise ValueError(f"Invalid sample width: {AUDIO_SAMPLE_WIDTH}")
        
        # Validate transcription parameters
        if MIN_CHUNKS_FOR_TRANSCRIPTION <= 0:
            raise ValueError(f"Invalid min chunks: {MIN_CHUNKS_FOR_TRANSCRIPTION}")
        
        if MAX_CHUNK_BUFFER <= 0:
            raise ValueError(f"Invalid max buffer: {MAX_CHUNK_BUFFER}")
        
        if MAX_WORKERS <= 0:
            raise ValueError(f"Invalid max workers: {MAX_WORKERS}")
        
        return True
        
    except ValueError as e:
        print(f"Configuration validation error: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error during configuration validation: {e}")
        return False


if __name__ == "__main__":
    # Test configuration validation
    if validate_config():
        print("Configuration validation passed!")
        print(f"Current config: {get_config()}")
    else:
        print("Configuration validation failed!")
