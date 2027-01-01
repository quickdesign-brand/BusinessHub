"""Production entry point. Requires HTTPS and a PostgreSQL database."""
from .settings import *
from django.core.exceptions import ImproperlyConfigured

DEBUG = False
SECRET_KEY = os.environ['BUSINESSHUB_SECRET']
ALLOWED_HOSTS = [h.strip() for h in os.environ['BUSINESSHUB_HOSTS'].split(',') if h.strip()]
if len(set(SECRET_KEY)) < 8 or len(SECRET_KEY) < 50 or not ALLOWED_HOSTS or '*' in ALLOWED_HOSTS:
    raise ImproperlyConfigured('Provide a long random secret and explicit allowed hosts.')

DATABASES = {'default': {
    'ENGINE':'django.db.backends.postgresql',
    'HOST':os.environ['PGHOST'], 'PORT':os.getenv('PGPORT','5432'),
    'NAME':os.environ['PGDATABASE'], 'USER':os.environ['PGUSER'],
    'PASSWORD':os.environ['PGPASSWORD'],
    'OPTIONS':{'sslmode':'verify-full','sslrootcert':os.environ['PGSSLROOTCERT']},
}}
STATIC_URL = '/static/'
MIDDLEWARE.insert(1,'whitenoise.middleware.WhiteNoiseMiddleware')
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 3600
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_HTTPONLY = True
if os.getenv('TRUST_HTTPS_PROXY') == '1':
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO','https')
