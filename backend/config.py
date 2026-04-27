import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'pixel-art-secret-key-2024'
    CORS_HEADERS = 'Content-Type'
    SOCKETIO_ASYNC_MODE = 'eventlet'
    
    MAX_ROOMS = 100
    MAX_PLAYERS_PER_ROOM = 5
    SYNC_INTERVAL = 1
    
    DEFAULT_PIXEL_COLOR = '#e8e8e8'
    DEFAULT_PIXEL_SHAPE = 'rounded'
