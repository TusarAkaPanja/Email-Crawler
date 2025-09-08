"""
ASGI config for core_services project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.0/howto/deployment/asgi/
"""

import os
import django
from django.conf import settings
from django.core.asgi import get_asgi_application

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core_services.settings')
django.setup()

# Import Channels modules after Django setup
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from channels.security.websocket import AllowedHostsOriginValidator

# Import our routing configuration
from .routing import websocket_urlpatterns

# Initialize Django ASGI application
django_asgi_app = get_asgi_application()

# Configure the ASGI application with Channels support
application = ProtocolTypeRouter({
    # Django's ASGI application to handle traditional HTTP requests
    "http": django_asgi_app,

    # WebSocket handler
    "websocket": AllowedHostsOriginValidator(
        AuthMiddlewareStack(
            URLRouter(
                websocket_urlpatterns
            )
        )
    ),
}) 