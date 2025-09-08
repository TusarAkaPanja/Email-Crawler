"""
Simplified Faster-Whisper service for real-time audio transcription.

This service provides simple audio processing:
- Process audio chunks immediately
- Handle internal chunking for large audio
- Send transcription results via callback
"""

import asyncio
import logging
import tempfile
import os
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from datetime import datetime
import wave
from concurrent.futures import ThreadPoolExecutor
import threading

try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    WhisperModel = None

logger = logging.getLogger(__name__)


@dataclass
class AudioChunk:
    """Represents an audio chunk with metadata."""
    chunk_id: str
    data: bytes
    sequence_number: int
    timestamp: datetime
    size: int
    is_final: bool = False


@dataclass
class TranscriptionResult:
    """Represents a transcription result."""
    text: str
    confidence: float
    language: str
    chunk_id: str
    sequence_number: int
    timestamp: datetime
    is_partial: bool = False
    is_final: bool = False


class WhisperTranscriptionService:
    """
    Simplified service for handling real-time audio transcription using Faster-Whisper.
    
    This service provides:
    - Immediate audio processing
    - Internal chunking for large audio
    - Simple transcription results
    """
    
    def __init__(self, model_size: str = "base", device: str = "cpu", compute_type: str = "int8", preloaded_model: Optional[WhisperModel] = None):
        """
        Initialize the Whisper transcription service.
        
        Args:
            model_size: Size of the Whisper model ('tiny', 'base', 'small', 'medium', 'large')
            device: Device to run inference on ('cpu', 'cuda', 'auto')
            compute_type: Compute type for quantization ('int8', 'float16', 'float32')
            preloaded_model: Optional preloaded WhisperModel instance
        """
        if not WHISPER_AVAILABLE:
            raise ImportError("Faster-Whisper is not available. Please install it first.")
        
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        
        # Initialize the model
        self._model: Optional[WhisperModel] = preloaded_model
        self._model_lock = threading.Lock() if preloaded_model is None else None
        
        # Thread pool for transcription
        self._executor = ThreadPoolExecutor(max_workers=2)
        
        # Audio format settings
        self.sample_rate = 16000
        self.channels = 1
        self.sample_width = 2  # 16-bit
        
        # Callback for transcription results
        self.transcription_callback: Optional[Callable[[str, TranscriptionResult], None]] = None
        
        # Maximum audio size before internal chunking (10MB - very generous limit)
        self.max_audio_size = 10 * 1024 * 1024
        
        if preloaded_model:
            logger.info(f"WhisperTranscriptionService initialized with preloaded model: {model_size}")
        else:
            logger.info(f"WhisperTranscriptionService initialized with model: {model_size}")
    
    def set_transcription_callback(self, callback: Callable[[str, TranscriptionResult], None]):
        """Set callback function for transcription results."""
        self.transcription_callback = callback
    
    async def process_audio_chunk(self, session_id: str, chunk: AudioChunk) -> bool:
        """
        Process an audio chunk immediately.
        
        Args:
            session_id: Session identifier
            chunk: Audio chunk to process
            
        Returns:
            True if chunk processed successfully, False otherwise
        """
        try:
            logger.info(f"Processing audio chunk {chunk.chunk_id} for session {session_id}")
            
            # Check if audio is too large and needs internal chunking
            if len(chunk.data) > self.max_audio_size:
                logger.info(f"Audio chunk too large ({len(chunk.data)} bytes), splitting internally")
                return await self._process_large_audio(session_id, chunk)
            else:
                return await self._transcribe_audio_chunk(session_id, chunk)
                
        except Exception as e:
            logger.error(f"Failed to process audio chunk {chunk.chunk_id}: {str(e)}")
            return False
    
    async def _process_large_audio(self, session_id: str, chunk: AudioChunk) -> bool:
        """Process large audio by splitting it into smaller chunks."""
        try:
            # Split audio into smaller chunks
            chunk_size = self.max_audio_size // 2  # Use half the max size for safety
            audio_data = chunk.data
            total_chunks = (len(audio_data) + chunk_size - 1) // chunk_size
            
            logger.info(f"Splitting {len(audio_data)} bytes into {total_chunks} chunks")
            
            for i in range(total_chunks):
                start = i * chunk_size
                end = min(start + chunk_size, len(audio_data))
                chunk_data = audio_data[start:end]
                
                # Create sub-chunk
                sub_chunk = AudioChunk(
                    chunk_id=f"{chunk.chunk_id}_part_{i+1}",
                    data=chunk_data,
                    sequence_number=chunk.sequence_number,
                    timestamp=chunk.timestamp,
                    size=len(chunk_data),
                    is_final=(i == total_chunks - 1) and chunk.is_final
                )
                
                # Process sub-chunk
                success = await self._transcribe_audio_chunk(session_id, sub_chunk)
                if not success:
                    logger.error(f"Failed to process sub-chunk {i+1} of {total_chunks}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to process large audio: {str(e)}")
            return False
    
    async def _transcribe_audio_chunk(self, session_id: str, chunk: AudioChunk) -> bool:
        """Transcribe a single audio chunk."""
        try:
            # Create temporary audio file
            temp_audio_file = await self._create_temp_audio_file(chunk)
            if not temp_audio_file:
                return False
            
            try:
                # Transcribe audio
                loop = asyncio.get_event_loop()
                transcription = await loop.run_in_executor(
                    self._executor,
                    self._transcribe_audio_file,
                    temp_audio_file
                )
                
                if transcription and transcription.get('text', '').strip():
                    # Create result
                    result = TranscriptionResult(
                        text=transcription['text'],
                        confidence=transcription['confidence'],
                        language=transcription['language'],
                        chunk_id=chunk.chunk_id,
                        sequence_number=chunk.sequence_number,
                        timestamp=datetime.utcnow(),
                        is_partial=not chunk.is_final,
                        is_final=chunk.is_final
                    )
                    
                    # Send result via callback
                    if self.transcription_callback:
                        try:
                            logger.info(f"Sending transcription result: {result.text[:50]}...")
                            self.transcription_callback(session_id, result)
                        except Exception as e:
                            logger.error(f"Error in transcription callback: {str(e)}")
                    else:
                        logger.warning("No transcription callback set")
                    
                    return True
                else:
                    logger.warning(f"No transcription result for chunk {chunk.chunk_id}")
                    return False
                
            finally:
                # Cleanup temporary file
                if os.path.exists(temp_audio_file):
                    os.remove(temp_audio_file)
            
        except Exception as e:
            logger.error(f"Failed to transcribe audio chunk: {str(e)}")
            return False
    
    def _transcribe_audio_file(self, audio_file_path: str) -> Optional[Dict[str, Any]]:
        """
        Transcribe an audio file using Faster-Whisper.
        
        Args:
            audio_file_path: Path to the audio file
            
        Returns:
            Transcription result dictionary or None if failed
        """
        try:
            logger.info(f"Transcribing audio file: {audio_file_path}")
            
            if self._model_lock is not None:
                with self._model_lock:
                    if self._model is None:
                        logger.error("Whisper model not loaded")
                        return None
                    
                    # Transcribe audio
                    segments, info = self._model.transcribe(
                        audio_file_path,
                        beam_size=5,
                        language="en",
                        vad_filter=True,
                        vad_parameters=dict(min_silence_duration_ms=500)
                    )
            else:
                # No lock needed for preloaded model
                if self._model is None:
                    logger.error("Whisper model not loaded")
                    return None
                
                # Transcribe audio
                segments, info = self._model.transcribe(
                    audio_file_path,
                    beam_size=5,
                    language="en",
                    vad_filter=True,
                    vad_parameters=dict(min_silence_duration_ms=500)
                )
            
            # Collect transcription text
            text_parts = []
            total_confidence = 0.0
            segment_count = 0
            
            for segment in segments:
                if segment.text.strip():  # Only include non-empty segments
                    text_parts.append(segment.text.strip())
                    total_confidence += segment.avg_logprob
                    segment_count += 1
            
            if text_parts:
                full_text = " ".join(text_parts).strip()
                avg_confidence = total_confidence / segment_count if segment_count > 0 else 0.0
                
                logger.info(f"Transcription completed: {full_text} (confidence: {avg_confidence})")
                
                return {
                    'text': full_text,
                    'confidence': avg_confidence,
                    'language': info.language,
                    'language_probability': info.language_probability
                }
            else:
                logger.warning("No transcription segments found")
                return None
                
        except Exception as e:
            logger.error(f"Failed to transcribe audio file {audio_file_path}: {str(e)}")
            return None
    
    async def _create_temp_audio_file(self, chunk: AudioChunk) -> Optional[str]:
        """
        Create a temporary audio file from an audio chunk.
        
        Args:
            chunk: Audio chunk to convert to file
            
        Returns:
            Path to temporary audio file or None if failed
        """
        try:
            # Create temporary file
            temp_file = tempfile.NamedTemporaryFile(
                suffix=".wav",
                delete=False,
                mode="wb"
            )
            temp_file_path = temp_file.name
            temp_file.close()
            
            logger.info(f"Creating temp audio file: {temp_file_path}, size: {len(chunk.data)} bytes")
            
            # Write WAV file
            with wave.open(temp_file_path, 'wb') as wav_file:
                wav_file.setnchannels(self.channels)
                wav_file.setsampwidth(self.sample_width)
                wav_file.setframerate(self.sample_rate)
                wav_file.writeframes(chunk.data)
            
            # Verify file was created
            if os.path.exists(temp_file_path):
                file_size = os.path.getsize(temp_file_path)
                logger.info(f"Created temp audio file: {temp_file_path}, size: {file_size} bytes")
                return temp_file_path
            else:
                logger.error("Temp audio file was not created")
                return None
            
        except Exception as e:
            logger.error(f"Failed to create temporary audio file: {str(e)}")
            return None
    
    def cleanup(self):
        """Cleanup resources."""
        try:
            self._executor.shutdown(wait=True)
            logger.info("WhisperTranscriptionService cleaned up")
        except Exception as e:
            logger.error(f"Error during cleanup: {str(e)}")