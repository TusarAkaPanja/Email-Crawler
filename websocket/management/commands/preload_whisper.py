"""
Django management command to preload the Whisper model.

This command initializes the Whisper model during application startup
to avoid loading delays during WebSocket connections.
"""

import asyncio
import logging
from django.core.management.base import BaseCommand
from websocket.model_manager import initialize_whisper_model, get_model_status

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Preload the Whisper model for faster WebSocket connections'

    def add_arguments(self, parser):
        parser.add_argument(
            '--timeout',
            type=int,
            default=60,
            help='Timeout in seconds for model loading (default: 60)'
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output'
        )

    def handle(self, *args, **options):
        timeout = options['timeout']
        verbose = options['verbose']
        
        if verbose:
            self.stdout.write("Starting Whisper model preloading...")
        
        try:
            # Run the async initialization
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                # Initialize with timeout
                result = loop.run_until_complete(
                    asyncio.wait_for(
                        initialize_whisper_model(),
                        timeout=timeout
                    )
                )
                
                if result:
                    self.stdout.write(
                        self.style.SUCCESS('Whisper model preloaded successfully!')
                    )
                    
                    if verbose:
                        status = get_model_status()
                        self.stdout.write(f"Model status: {status}")
                else:
                    self.stdout.write(
                        self.style.ERROR('Failed to preload Whisper model')
                    )
                    return
                    
            finally:
                loop.close()
                
        except asyncio.TimeoutError:
            self.stdout.write(
                self.style.ERROR(f'Model loading timed out after {timeout} seconds')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error preloading model: {str(e)}')
            )
            logger.error(f"Error in preload_whisper command: {str(e)}")
