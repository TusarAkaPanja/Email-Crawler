"""
Management command to test WebSocket functionality.

This command can be used to test WebSocket connections, send test messages,
and monitor WebSocket server status.
"""

import asyncio
import json
import logging
import websockets
import time
from typing import Optional

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)
User = get_user_model()


class Command(BaseCommand):
    """
    Test WebSocket functionality
    """

    help = 'Test WebSocket connections and functionality'

    def add_arguments(self, parser):
        parser.add_argument(
            '--host',
            default='localhost',
            help='WebSocket server host (default: localhost)'
        )
        parser.add_argument(
            '--port',
            type=int,
            default=8000,
            help='WebSocket server port (default: 8000)'
        )
        parser.add_argument(
            '--test-type',
            choices=['echo', 'audio', 'stress'],
            default='echo',
            help='Type of test to run (default: echo)'
        )
        parser.add_argument(
            '--num-clients',
            type=int,
            default=1,
            help='Number of concurrent clients for stress test (default: 1)'
        )
        parser.add_argument(
            '--messages',
            type=int,
            default=5,
            help='Number of messages to send per client (default: 5)'
        )
        parser.add_argument(
            '--secure',
            action='store_true',
            help='Use WSS instead of WS (secure connection)'
        )

    def handle(self, *args, **options):
        """Main command handler."""
        host = options['host']
        port = options['port']
        test_type = options['test_type']
        num_clients = options['num_clients']
        num_messages = options['messages']
        secure = options['secure']

        protocol = 'wss' if secure else 'ws'
        base_url = f'{protocol}://{host}:{port}'

        self.stdout.write(
            self.style.SUCCESS(f'Starting WebSocket test: {test_type}')
        )
        self.stdout.write(f'Server: {base_url}')
        self.stdout.write(f'Test type: {test_type}')

        try:
            if test_type == 'echo':
                self.test_echo_connection(base_url, num_messages)
            elif test_type == 'audio':
                self.test_audio_connection(base_url)
            elif test_type == 'stress':
                self.test_stress(base_url, num_clients, num_messages)

        except Exception as e:
            raise CommandError(f'WebSocket test failed: {str(e)}')

    def test_echo_connection(self, base_url: str, num_messages: int):
        """Test basic echo WebSocket connection."""
        self.stdout.write('Testing echo connection...')

        async def test_echo():
            uri = f'{base_url}/ws/echo/'

            try:
                async with websockets.connect(uri) as websocket:
                    self.stdout.write(
                        self.style.SUCCESS('✓ Connected to echo WebSocket')
                    )

                    # Test ping/pong
                    await websocket.send(json.dumps({'type': 'ping'}))
                    response = await websocket.recv()
                    data = json.loads(response)

                    if data.get('type').lower() == 'pong':
                        self.stdout.write(
                            self.style.SUCCESS('✓ Ping/pong test passed')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING('⚠ Ping/pong test failed')
                        )

                    # Send test messages
                    for i in range(num_messages):
                        message = f'Test message {i + 1}'
                        await websocket.send(json.dumps({
                            'type': 'echo',
                            'message': message
                        }))

                        response = await websocket.recv()
                        response_data = json.loads(response)

                        if response_data.get('type').lower() == 'echo_response':
                            self.stdout.write(
                                f'✓ Message {i + 1}: {message} -> {response_data.get("message")}'
                            )
                        else:
                            self.stdout.write(
                                self.style.WARNING(f'⚠ Unexpected response: {response_data}')
                            )

                        await asyncio.sleep(0.1)  # Small delay between messages

                    self.stdout.write(
                        self.style.SUCCESS(f'✓ Echo test completed ({num_messages} messages)')
                    )

            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Echo test failed: {str(e)}')
                )
                raise

        # Run the async test
        asyncio.run(test_echo())

    def test_audio_connection(self, base_url: str):
        """Test simplified audio WebSocket connection."""
        self.stdout.write('Testing simplified audio connection...')

        async def test_audio():
            uri = f'{base_url}/ws/audio/'

            try:
                async with websockets.connect(uri) as websocket:
                    self.stdout.write(
                        self.style.SUCCESS('✓ Connected to audio WebSocket')
                    )

                    # Wait for connection established message with session ID
                    response = await websocket.recv()
                    response_data = json.loads(response)

                    if response_data.get('type') == 'connection_established':
                        session_id = response_data.get('session_id')
                        self.stdout.write(
                            self.style.SUCCESS(f'✓ Session auto-created: {session_id}')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(f'⚠ Unexpected response: {response_data}')
                        )
                        return

                    # Wait for model ready message
                    response = await websocket.recv()
                    response_data = json.loads(response)

                    if response_data.get('type') == 'model_ready':
                        self.stdout.write(
                            self.style.SUCCESS('✓ Whisper model ready')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(f'⚠ Unexpected response: {response_data}')
                        )
                        return

                    # Send Base64 encoded audio chunk
                    import base64
                    dummy_audio = b'\x00\x01\x02\x03' * 256  # 1KB dummy data
                    audio_data_b64 = base64.b64encode(dummy_audio).decode('utf-8')
                    
                    await websocket.send(json.dumps({
                        'type': 'audio_chunk',
                        'audio_data': audio_data_b64,
                        'chunk_id': 'test-chunk-1',
                        'sequence_number': 1,
                        'compressed': False
                    }))

                    response = await websocket.recv()
                    response_data = json.loads(response)

                    if response_data.get('type') == 'audio_chunk_received':
                        self.stdout.write(
                            self.style.SUCCESS('✓ Base64 audio chunk received')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(f'⚠ Unexpected response: {response_data}')
                        )

                    # Test ping/pong
                    await websocket.send(json.dumps({'type': 'ping'}))
                    response = await websocket.recv()
                    response_data = json.loads(response)

                    if response_data.get('type') == 'pong':
                        self.stdout.write(
                            self.style.SUCCESS('✓ Ping/pong test passed')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING('⚠ Ping/pong test failed')
                        )

                    self.stdout.write(
                        self.style.SUCCESS('✓ Simplified audio test completed')
                    )

            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Audio test failed: {str(e)}')
                )
                raise

        # Run the async test
        asyncio.run(test_audio())

    def test_stress(self, base_url: str, num_clients: int, num_messages: int):
        """Run stress test with multiple concurrent clients."""
        self.stdout.write(f'Testing with {num_clients} concurrent clients...')

        async def client_test(client_id: int):
            """Individual client test function."""
            uri = f'{base_url}/ws/echo/'

            try:
                async with websockets.connect(uri) as websocket:
                    for i in range(num_messages):
                        message = f'Client {client_id} - Message {i + 1}'
                        await websocket.send(json.dumps({
                            'type': 'echo',
                            'message': message
                        }))

                        response = await websocket.recv()
                        response_data = json.loads(response)

                        if response_data.get('type') != 'echo_response':
                            self.stdout.write(
                                self.style.WARNING(f'Client {client_id}: Unexpected response')
                            )

                    return f'Client {client_id}: Completed {num_messages} messages'

            except Exception as e:
                return f'Client {client_id}: Failed - {str(e)}'

        async def run_stress_test():
            """Run all clients concurrently."""
            start_time = time.time()

            # Create tasks for all clients
            tasks = [client_test(i + 1) for i in range(num_clients)]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            end_time = time.time()
            duration = end_time - start_time

            # Process results
            success_count = 0
            for result in results:
                if isinstance(result, Exception):
                    self.stdout.write(
                        self.style.ERROR(f'✗ Error: {result}')
                    )
                else:
                    self.stdout.write(
                        self.style.SUCCESS(f'✓ {result}')
                    )
                    success_count += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f'Stress test completed: {success_count}/{num_clients} clients successful '
                    f'in {duration:.2f} seconds'
                )
            )

        # Run the stress test
        asyncio.run(run_stress_test())

    def get_connection_info(self):
        """Get connection information for display."""
        return {
            'redis_url': getattr(settings, 'REDIS_URL', 'Not configured'),
            'channel_layers': getattr(settings, 'CHANNEL_LAYERS', {}),
            'asgi_app': getattr(settings, 'ASGI_APPLICATION', 'Not configured'),
        }
