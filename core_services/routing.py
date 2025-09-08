"""
WebSocket routing configuration for Django Channels.

This module defines the URL patterns for WebSocket connections and routes them
to the appropriate consumers.
"""

from django.urls import re_path, path
from websocket.consumers import EchoConsumer, AudioConsumer

# frontend can be connected through the following urls: wss://localhost:8000/ws/echo/

# WebSocket URL patterns
websocket_urlpatterns = [
    # Echo consumer for testing - echoes back text messages
    re_path(r'ws/echo/$', EchoConsumer.as_asgi()),

    # Audio consumer for handling audio chunks
    re_path(r'ws/audio/$', AudioConsumer.as_asgi()),

    # Organization-specific audio consumer
    re_path(r'ws/audio/(?P<connection_key>[^/]+)/(?P<template_uuid>[^/]+)/$', AudioConsumer.as_asgi()),

    # User-specific echo consumer
    re_path(r'ws/user/(?P<user_id>\d+)/echo/$', EchoConsumer.as_asgi()),
]
