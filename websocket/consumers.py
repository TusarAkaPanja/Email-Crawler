"""
WebSocket consumers for the CliniDent application.

This module contains consumers for handling WebSocket connections,
including text echo functionality and real-time audio transcription.
"""

import json
import logging
import asyncio
import uuid
import base64
import gzip
from typing import Dict, Any, Optional
from datetime import datetime

from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser

from accounts.models import User
# from websocket.models import ConnectionKey
from websocket.whisper_service import WhisperTranscriptionService, AudioChunk
from websocket.whisper_config import get_config, validate_config, get_transmission_config
from websocket.model_manager import get_whisper_model, is_whisper_ready, model_manager
from websocket.openai_services import analyze_dental_transcription
from template_engine.models import Template

logger = logging.getLogger(__name__)


class EchoConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer that echoes back text messages.

    This consumer demonstrates basic WebSocket functionality and can be used
    for testing WebSocket connections.
    """

    async def connect(self):
        """Handle WebSocket connection."""
        logger.info(f"WebSocket connection attempt from {self.scope['client']}")

        # Accept the connection
        await self.accept()

        # Send welcome message
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'message': 'WebSocket connection established successfully',
            'timestamp': self.get_timestamp()
        }))

        logger.info("WebSocket connection established")

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        logger.info(f"WebSocket disconnected with code: {close_code}")

    async def receive(self, text_data=None, bytes_data=None):
        """Handle incoming messages."""
        try:
            if text_data:
                # Handle text messages
                data = json.loads(text_data)
                message_type = data.get('type', 'echo')

                if message_type == 'echo':
                    # Echo back the message
                    response = {
                        'type': 'echo_response',
                        'message': data.get('message', ''),
                        'timestamp': self.get_timestamp(),
                        'original_data': data
                    }
                    await self.send(text_data=json.dumps(response))

                elif message_type == 'ping':
                    # Handle ping messages
                    await self.send(text_data=json.dumps({
                        'type': 'pong',
                        'timestamp': self.get_timestamp()
                    }))

            elif bytes_data:
                # Handle binary data (though this consumer is primarily for text)
                await self.send(text_data=json.dumps({
                    'type': 'binary_received',
                    'size': len(bytes_data),
                    'message': 'Binary data received but not processed by EchoConsumer',
                    'timestamp': self.get_timestamp()
                }))

        except json.JSONDecodeError:
            # Handle invalid JSON
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON format',
                'timestamp': self.get_timestamp()
            }))
        except Exception as e:
            logger.error(f"Error in EchoConsumer.receive: {str(e)}")
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': f'Error processing message: {str(e)}',
                'timestamp': self.get_timestamp()
            }))

    def get_timestamp(self) -> str:
        """Get current timestamp in ISO format."""
        from datetime import datetime
        return datetime.utcnow().isoformat()


class AudioConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time audio transcription.

    This consumer handles Base64 encoded audio chunks, transcribes them using Faster-Whisper,
    and provides real-time transcription results through WebSocket.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.connection_key: Optional[str] = None
        self.template_uuid: Optional[str] = None
        self.user: Optional[User] = None
        
        # Whisper transcription service
        self.whisper_service: Optional[WhisperTranscriptionService] = None
        
        # Session management - auto-created on connect
        self.session_id: Optional[str] = None
        self.chunk_sequence_counter = 0
        
        # Configuration
        self.config = get_config()

    async def connect(self):
        try:
            """Handle WebSocket connection."""
            logger.info(f"WebSocket connection attempt from {self.scope['client']}")

            # Extract organization UUID from URL if present
            # self.connection_key = self.scope['url_route']['kwargs'].get('connection_key') or None
            self.template_uuid = self.scope['url_route']['kwargs'].get('template_uuid') or None

            self.user = self.scope.get('user', None)

            # if not await self.validate_connection_key():
            #     await self.close(code=4001) 
            #     return

            # Accept the connection immediately to prevent timeout
            await self.accept()

            # Create session automatically
            self.session_id = str(uuid.uuid4())
            
            # Send initial status message with session ID
            await self.send(text_data=json.dumps({
                'type': 'connection_established',
                'message': 'WebSocket connection established successfully',
                'session_id': self.session_id,
                'timestamp': self.get_timestamp()
            }))

            # Check if Whisper model is ready
            if not is_whisper_ready():
                # Send loading status and start keepalive
                await self.send(text_data=json.dumps({
                    'type': 'model_loading',
                    'message': 'Whisper model is loading, please wait...',
                    'timestamp': self.get_timestamp()
                }))
                
                # Start keepalive task
                self.keepalive_task = asyncio.create_task(self._keepalive_during_loading())
                
                # Wait for model to be ready
                try:
                    await self._wait_for_model_ready()
                except TimeoutError:
                    await self.send(text_data=json.dumps({
                        'type': 'model_error',
                        'message': 'Model loading timeout. Please try again later.',
                        'timestamp': self.get_timestamp()
                    }))
                    await self.close(code=4002)  # Model timeout
                    return
                finally:
                    # Cancel keepalive task
                    if hasattr(self, 'keepalive_task'):
                        self.keepalive_task.cancel()
                        try:
                            await self.keepalive_task
                        except asyncio.CancelledError:
                            pass

            # Initialize Whisper service with preloaded model
            try:
                await self._initialize_whisper_service()
                
                # Set up transcription callback
                if self.whisper_service:
                    logger.info(f"Setting up transcription callback for session {self.session_id}")
                    self.whisper_service.set_transcription_callback(self._on_transcription_result)
                    logger.info(f"Whisper service ready for session {self.session_id}")
                
            except Exception as e:
                logger.error(f"Failed to initialize Whisper service: {str(e)}")
                await self.send(text_data=json.dumps({
                    'type': 'model_error',
                    'message': 'Failed to initialize transcription service.',
                    'timestamp': self.get_timestamp()
                }))
                await self.close(code=4003)  # Service initialization error
                return

            # Send ready message
            await self.send(text_data=json.dumps({
                'type': 'model_ready',
                'message': 'Whisper model is ready for transcription',
                'session_id': self.session_id,
                'timestamp': self.get_timestamp()
            }))

            logger.info("WebSocket connection established and model ready")
        except Exception as e:
            logger.error(f"Error in AudioConsumer.connect: {str(e)}")
            await self.close(code=4001)  # Unauthorized
            return

    async def disconnect(self, close_code):
        try:
            """Handle WebSocket disconnection and cleanup."""
            logger.info(f"Audio WebSocket disconnected with code: {close_code}")

            # Cleanup Whisper service
            if self.whisper_service:
                self.whisper_service.cleanup()

        except Exception as e:
            logger.error(f"Error in AudioConsumer.disconnect: {str(e)}")

    async def receive(self, text_data=None, bytes_data=None):
        """Handle incoming audio data and control messages."""
        try:
            if text_data:
                # Handle control messages and Base64 encoded audio
                data = json.loads(text_data)
                message_type = data.get('type', '')

                if message_type == 'audio_chunk':
                    # Handle Base64 encoded audio chunk
                    await self.handle_audio_chunk(data)
                elif message_type == 'ping':
                    await self.send_pong()
                elif message_type == 'get_session_status':
                    await self.send(text_data=json.dumps({
                        'type': 'session_status',
                        'session_id': self.session_id,
                        'status': 'active',
                        'timestamp': self.get_timestamp()
                    }))

            elif bytes_data:
                # Reject binary data - only Base64 is supported
                await self.send_error("Binary audio data not supported. Please use Base64 encoding.")

        except json.JSONDecodeError:
            await self.send_error("Invalid JSON format")
        except Exception as e:
            logger.error(f"Error in AudioConsumer.receive: {str(e)}")
            await self.send_error(f"Error processing message: {str(e)}")


    async def handle_audio_chunk(self, data: Dict[str, Any]):
        """Handle Base64 encoded audio chunk data for transcription."""
        try:
            if not self.whisper_service:
                await self.send_error("Whisper service not initialized")
                return

            # Extract Base64 encoded audio data
            audio_data_b64 = data.get('audio_data')
            if not audio_data_b64:
                await self.send_error("Missing audio_data in message")
                return

            # Decode Base64 data
            try:
                audio_data_bytes = base64.b64decode(audio_data_b64)
            except Exception as e:
                await self.send_error(f"Invalid Base64 audio data: {str(e)}")
                return

            # Check if data is compressed
            is_compressed = data.get('compressed', False)
            if is_compressed:
                try:
                    audio_data_bytes = gzip.decompress(audio_data_bytes)
                except Exception as e:
                    await self.send_error(f"Failed to decompress audio data: {str(e)}")
                    return

            # Generate chunk ID and sequence number
            chunk_id = data.get('chunk_id', str(uuid.uuid4()))
            sequence_number = data.get('sequence_number', self.chunk_sequence_counter + 1)
            self.chunk_sequence_counter = max(self.chunk_sequence_counter, sequence_number)

            # Create audio chunk
            chunk = AudioChunk(
                chunk_id=chunk_id,
                data=audio_data_bytes,
                sequence_number=sequence_number,
                timestamp=datetime.utcnow(),
                size=len(audio_data_bytes),
                is_final=data.get('is_final', False)
            )

            # Process audio chunk immediately
            success = await self.whisper_service.process_audio_chunk(self.session_id, chunk)
            
            if success:
                # Send acknowledgment
                await self.send(text_data=json.dumps({
                    'type': 'audio_chunk_received',
                    'session_id': self.session_id,
                    'chunk_id': chunk_id,
                    'sequence_number': sequence_number,
                    'chunk_size': len(audio_data_bytes),
                    'compressed': is_compressed,
                    'timestamp': self.get_timestamp()
                }))

                logger.info(f"Audio chunk {chunk_id} processed successfully for session {self.session_id}")
            else:
                await self.send_error("Failed to process audio chunk")

        except Exception as e:
            logger.error(f"Error handling audio chunk: {str(e)}")
            await self.send_error(f"Error processing audio chunk: {str(e)}")


    async def _keepalive_during_loading(self):
        """Send keepalive messages during model loading to prevent connection timeout."""
        try:
            while not is_whisper_ready():
                await asyncio.sleep(2)  # Send keepalive every 2 seconds
                await self.send(text_data=json.dumps({
                    'type': 'keepalive',
                    'message': 'Model still loading...',
                    'timestamp': self.get_timestamp()
                }))
        except asyncio.CancelledError:
            logger.debug("Keepalive task cancelled")
        except Exception as e:
            logger.error(f"Error in keepalive task: {str(e)}")

    async def _wait_for_model_ready(self, timeout: int = 60):
        """Wait for the Whisper model to be ready."""
        try:
            # Use the model manager's ensure_model_ready method
            success = await model_manager.ensure_model_ready(timeout)
            if not success:
                raise TimeoutError("Model loading timeout")
        except Exception as e:
            logger.error(f"Error waiting for model: {str(e)}")
            raise

    async def _initialize_whisper_service(self):
        """Initialize the Whisper transcription service with preloaded model."""
        try:
            # Validate configuration
            if not validate_config():
                logger.error("Invalid Whisper configuration")
                raise ValueError("Invalid Whisper configuration")

            # Get configuration
            config = get_config()
            whisper_config = config['whisper']
            transcription_config = config['transcription']

            # Get preloaded model
            preloaded_model = get_whisper_model()
            if not preloaded_model:
                raise ValueError("Whisper model not available")

            # Initialize Whisper service with preloaded model
            self.whisper_service = WhisperTranscriptionService(
                model_size=whisper_config['model_size'],
                device=whisper_config['device'],
                compute_type=whisper_config['compute_type']
            )

            # Set the preloaded model instead of loading a new one
            self.whisper_service._model = preloaded_model
            self.whisper_service._model_lock = None  # No need for locking with preloaded model
            
            logger.info("Whisper transcription service initialized with preloaded model")

        except Exception as e:
            logger.error(f"Failed to initialize Whisper service: {str(e)}")
            raise


    async def send_pong(self):
        """Send pong response to ping."""
        await self.send(text_data=json.dumps({
            'type': 'pong',
            'timestamp': self.get_timestamp()
        }))


    # @database_sync_to_async
    # def validate_connection_key(self) -> bool:
    #     """Validate user's access to the specified connection key."""
    #     try:
    #         connection_key = ConnectionKey.objects.get(key=self.connection_key)

    #         return connection_key is not None

    #     except ConnectionKey.DoesNotExist:
    #         return False
    #     except Exception as e:
    #         logger.error(f"Error validating connection key: {str(e)}")
    #         return False

    async def send_error(self, message: str):
        """Send error message to client."""
        await self.send(text_data=json.dumps({
            'type': 'error',
            'message': message,
            'timestamp': self.get_timestamp()
        }))

    def _on_transcription_result(self, session_id: str, result):
        """Handle transcription result from whisper service."""
        try:
            logger.info(f"Received transcription result for session {session_id}: {result.text[:50]}...")
            # Create a task to send the result asynchronously
            asyncio.create_task(self._send_transcription_result(session_id, result))
        except Exception as e:
            logger.error(f"Error handling transcription result: {str(e)}")
    
    async def _send_transcription_result(self, session_id: str, result):
        """Send transcription result to client."""
        try:
            # Prepare basic transcription result
            transcription_data = {
                'type': 'transcription_result',
                'session_id': session_id,
                'text': result.text,
                'confidence': result.confidence,
                'language': result.language,
                'is_partial': result.is_partial,
                'is_final': result.is_final,
                'chunk_id': result.chunk_id,
                'sequence_number': result.sequence_number,
                'timestamp': result.timestamp.isoformat()
            }
            
            # If this is a final transcription and we have a template_uuid, analyze with AI
            if self.template_uuid and result.text.strip():
                try:
                    # Fetch template data
                    template_data = await self._get_template_data(self.template_uuid)
                    if template_data:
                        # Analyze transcription with AI
                        ai_analysis = await analyze_dental_transcription(result.text, template_data)
                        transcription_data['guessed_answers'] = ai_analysis
                        logger.info(f"AI analysis completed for session {session_id}")
                    else:
                        logger.warning(f"Template {self.template_uuid} not found for AI analysis")
                except Exception as e:
                    logger.error(f"Error in AI analysis: {str(e)}")
                    transcription_data['ai_error'] = str(e)
            
            await self.send(text_data=json.dumps(transcription_data))
            logger.info(f"Sent transcription result for session {session_id}: {result.text[:50]}...")
            
        except Exception as e:
            logger.error(f"Error sending transcription result: {str(e)}")

    @database_sync_to_async
    def _get_template_data(self, template_uuid: str) -> Optional[Dict[str, Any]]:
        """
        Fetch template data for AI analysis.
        
        Args:
            template_uuid: UUID of the template to fetch
            
        Returns:
            Template data dictionary or None if not found
        """
        try:
            template = Template.objects.filter(
                uuid=template_uuid,
                is_active=True,
                is_deleted=False
            ).prefetch_related(
                'sections__lines__action_items'
            ).first()
            
            if not template:
                return None
            
            # Build template data structure
            template_data = {
                'uuid': str(template.uuid),
                'name': template.name,
                'description': template.description,
                'sections': []
            }
            
            for section in template.sections.filter(is_active=True).order_by('order'):
                section_data = {
                    'uuid': str(section.uuid),
                    'name': section.name,
                    'description': section.description,
                    'lines': []
                }
                
                for line in section.lines.filter(is_active=True).order_by('order'):
                    line_data = {
                        'uuid': str(line.uuid),
                        'label': line.label,
                        'action_items': []
                    }
                    
                    for action_item in line.action_items.filter(is_active=True).order_by('order'):
                        action_item_data = {
                            'uuid': str(action_item.uuid),
                            'label': action_item.label,
                            'action_type': action_item.action_type,
                            'action_options': action_item.action_options or [],
                            'action_component': action_item.action_component,
                            'action_placeholder_text': action_item.action_placeholder_text,
                            'action_help_text': action_item.action_help_text,
                            'action_default_value': action_item.action_default_value,
                            'is_required': action_item.is_required
                        }
                        line_data['action_items'].append(action_item_data)
                    
                    section_data['lines'].append(line_data)
                
                template_data['sections'].append(section_data)
            
            return template_data
            
        except Exception as e:
            logger.error(f"Error fetching template data: {str(e)}")
            return None

    def get_timestamp(self) -> str:
        """Get current timestamp in ISO format."""
        from datetime import datetime
        return datetime.utcnow().isoformat()
