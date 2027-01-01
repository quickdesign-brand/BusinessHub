"""Production server entry point. Never enable development settings here."""
import ipaddress
import os

target = os.environ.get('DJANGO_SETTINGS_MODULE','hub.production')
if target not in ('hub.staging','hub.production'):
    raise RuntimeError('Choose staging or production settings.')
os.environ['DJANGO_SETTINGS_MODULE'] = target

from waitress import serve
from hub.wsgi import application

if __name__ == '__main__':
    options = {}
    if os.getenv('TRUST_HTTPS_PROXY') == '1':
        options['trusted_proxy'] = str(ipaddress.ip_address(os.environ['PROXY_IP']))
        options['trusted_proxy_headers'] = {'x-forwarded-proto'}
    serve(application, listen='0.0.0.0:8000', max_request_body_size=134217728,
          threads=4, **options)
