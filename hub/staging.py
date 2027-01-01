"""Isolated HTTPS staging. Supply a separate database and staging-only credentials."""
from .production import *

if os.getenv('ENABLE_SMTP') == '1':
    raise ImproperlyConfigured('External SMTP is disabled on staging.')
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
if RAZORPAY_KEY_ID and not RAZORPAY_KEY_ID.startswith('rzp_test_'):
    raise ImproperlyConfigured('Use a Razorpay test key only.')
if not DATABASES['default']['NAME'].endswith('_staging'):
    raise ImproperlyConfigured('Choose a separate database ending in _staging.')
SECURE_HSTS_SECONDS = 3600
