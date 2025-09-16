import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-change-this-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

ALLOWED_HOSTS = ['*']

# Application definition
DJANGO_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',  # Required for token blacklisting
    'corsheaders',
    'channels',  # Django Channels for WebSocket support
]

LOCAL_APPS = [
    'accounts',
    'authentication',
    'others',
    'template_engine',
    'inventory_management',
    'websocket',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'authentication.middleware.RoleBasedAuthMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core_services.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core_services.wsgi.application'

# Database with SSL certificate
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'clinident'),
        'USER': os.getenv('DB_USER', 'postgres'),
        'PASSWORD': os.getenv('DB_PASSWORD', '12345678'),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '5432'),
        'OPTIONS': {
            'sslmode': os.getenv('DB_SSL_MODE', 'verify-full'),  # Use verify-full for strict SSL
            'sslrootcert': os.getenv('DB_SSL_ROOT_CERT', str(BASE_DIR / 'data' / 'ca-certificate.crt')),
            'sslcert': os.getenv('DB_SSL_CLIENT_CERT', str(BASE_DIR / 'data' / 'client-certificate.crt')),
            'sslkey': os.getenv('DB_SSL_CLIENT_KEY', str(BASE_DIR / 'data' / 'client-key.key')),
        },
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Django REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# Simple JWT
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),  # 1 hour access token
    'REFRESH_TOKEN_LIFETIME': timedelta(days=30),  # 30 day refresh token for month-long sessions
    'ROTATE_REFRESH_TOKENS': False,  # Don't rotate refresh tokens - keep them valid for 30 days
    'BLACKLIST_AFTER_ROTATION': False,  # Not applicable since rotation is disabled
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': os.getenv('JWT_SECRET_KEY', SECRET_KEY),
    'VERIFYING_KEY': None,
    'AUDIENCE': None,
    'ISSUER': None,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
    'TOKEN_TYPE_CLAIM': 'token_type',
    # Custom claims for device and session tracking
    'USER_AUTHENTICATION_RULE': 'authentication.utils.custom_user_authentication_rule',
}

# Device and Location Tracking Settings
DEVICE_TRACKING = {
    'ENABLE_SINGLE_DEVICE_LOGIN': False,  # Allow multiple devices
    'MAX_CONCURRENT_DEVICES': 2,  # Fixed at 2 devices
    'DEVICE_TRUST_DURATION_DAYS': 30,
    'MAX_FAILED_LOGIN_ATTEMPTS': 5,
    'ACCOUNT_LOCK_DURATION_MINUTES': 30,
    'ENABLE_LOCATION_TRACKING': True,
    'SUSPICIOUS_LOGIN_NOTIFICATION': True,
}

# Geolocation API settings
GEOLOCATION_API = {
    'PROVIDER': 'ipapi',  # or 'ipstack', 'maxmind'
    # 'API_KEY': os.getenv('GEOLOCATION_API_KEY', ''),
    'ENABLE_VPN_DETECTION': True,
    'ENABLE_PROXY_DETECTION': True,
}

# Encryption settings for password security
AES_CRYPTO_KEY = os.getenv('AES_CRYPTO_KEY', 'AWDJKHQIBDHBQHBDHJkhkhKBbbJHBHJBJHDWB2080311DANMWNDJNAWJN2')

# SSO Configuration (for future implementation)
SSO_PROVIDERS = {
    'GOOGLE': {
        'CLIENT_ID': os.getenv('GOOGLE_SSO_CLIENT_ID', ''),
        'CLIENT_SECRET': os.getenv('GOOGLE_SSO_CLIENT_SECRET', ''),
        'ENABLED': False,
    },
    'MICROSOFT': {
        'CLIENT_ID': os.getenv('MICROSOFT_SSO_CLIENT_ID', ''),
        'CLIENT_SECRET': os.getenv('MICROSOFT_SSO_CLIENT_SECRET', ''),
        'TENANT_ID': os.getenv('MICROSOFT_SSO_TENANT_ID', ''),
        'ENABLED': False,
    },
    'SAML': {
        'ENTITY_ID': os.getenv('SAML_ENTITY_ID', ''),
        'SSO_URL': os.getenv('SAML_SSO_URL', ''),
        'X509_CERT': os.getenv('SAML_X509_CERT', ''),
        'ENABLED': False,
    }
}

# Session Management
SESSION_MANAGEMENT = {
    'SESSION_DURATION_DAYS': 30,
    'EXTEND_SESSION_ON_ACTIVITY': True,
    'TRACK_SESSION_ACTIVITY': True,
    'MAX_CONCURRENT_SESSIONS': 2, 
}

# CORS settings
# CORS_ALLOWED_ORIGINS = [
#     "http://localhost:3000",
#     "http://127.0.0.1:3000",
# ]

CORS_ALLOW_ALL_ORIGINS = True

CORS_ALLOW_CREDENTIALS = True

# Email Configuration for Office365
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.office365.com'
EMAIL_PORT = 587
EMAIL_HOST_USER = os.getenv('EMAIL_USER', 'tool.admin@baseel.com')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_PASSWORD', 'amCuJ&se6)QwLG^M123')
EMAIL_USE_TLS = True
EMAIL_USE_SSL = False
EMAIL_TIMEOUT = 60
EMAIL_USE_LOCALTIME = False

# From email address
DEFAULT_FROM_EMAIL = os.getenv('EMAIL_FROM', 'tool.admin@baseel.com')
SERVER_EMAIL = DEFAULT_FROM_EMAIL

# Email Settings for Development
if DEBUG:
    # Use console backend for development if EMAIL_BACKEND environment variable is set to console
    if os.getenv('EMAIL_BACKEND') == 'django.core.mail.backends.console.EmailBackend':
        EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Cache Configuration (Redis can still be used for caching if needed)
# CACHES = {
#     'default': {
#         'BACKEND': 'django_redis.cache.RedisCache',
#         'LOCATION': os.getenv('REDIS_URL', 'redis://localhost:6379/1'),
#         'OPTIONS': {
#             'CLIENT_CLASS': 'django_redis.client.DefaultClient',
#         }
#     }
# }

# Django Channels Configuration
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [os.getenv('REDIS_URL', 'redis://localhost:6379/0')],
            'host': os.getenv('REDIS_HOST', 'localhost'),  # Redis host
            'port': int(os.getenv('REDIS_PORT', '6379')),  # Redis port
            'password': os.getenv('REDIS_PASSWORD', ''),  # Redis password for authentication
            'capacity': 1500,  # Number of messages that can be pending in a channel
            'expiry': 60,      # Channel expiry time in seconds
            'group_expiry': 86400,  # Group expiry time in seconds (24 hours)
        },
    },
}

# ASGI Application Configuration
ASGI_APPLICATION = 'core_services.asgi.application'

# Frontend URL
FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:3000')

# OpenAI Configuration
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')

# Role-based Authentication Settings
ROLE_EXEMPT_URLS = [
    'api/auth/login/',
    'api/auth/register/',
    'api/auth/forgot-password/',
    'api/auth/reset-password/',
    'api/auth/refresh/',
    'api/auth/verify-email/',
    'api/auth/verify-otp/',
    'api/auth/resend-otp/',
    'api/auth/resend-verification/',
    'api/docs/',
    'api/schema/',
    'api/others/countries',
    'api/others/states',
    'api/others/currencies',
    'api/others/timezones',
] 