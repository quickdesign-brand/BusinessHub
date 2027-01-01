# Business Hub operations

## Local administrator

From the checkout in PowerShell run the following commands with the development environment active. Choose unique credentials at the interactive prompt. There are no default staff accounts.

    .venv\Scripts\python manage.py migrate
    .venv\Scripts\python manage.py createsuperuser

Sign in at http://127.0.0.1:8077/admin/ and use separate staff accounts for daily work. Grant staff status plus only the required model permissions. Avoid granting user or group management to operators.

- Support agents need view and change permissions on Case. These permissions expose all requester messages. Status and response are visible to the requester. Use a new case number for appeals and reference the original.
- Verification officers also need the verify_business permission. Check business name and ownership against independent public evidence before resolving. Do not open untrusted links or request private documents. Decline with an explanation if evidence is insufficient. A name change removes the badge. The badge makes no quality guarantee.
- Moderators need view and change permissions on Studio and Review. Hiding a studio removes the public listing and public access to its photographs and collections. Existing conversations and billing history remain available to participants. Hiding a review excludes it from rating totals. Use admin history to review changes.

## Staging checklist

1. Build the supplied container with Docker for Linux using docker build -t businesshub . from this directory. The build downloads checksum-pinned model weights and collects static assets. Runtime is non-root. For a non-container host install requirements-prod.txt and run setup_vision.py and manage.py collectstatic --noinput.
2. Configure DJANGO_SETTINGS_MODULE=hub.production. Supply BUSINESSHUB_SECRET (at least 50 random characters), BUSINESSHUB_HOSTS (comma-separated exact hostnames), PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD and PGSSLROOTCERT (mounted CA file path). Use the provider secret store. Provision a dedicated PostgreSQL database with backups. SQLite records are not imported automatically.
3. Terminate HTTPS at a trusted proxy. Set TRUST_HTTPS_PROXY=1 only if the proxy replaces incoming X-Forwarded-Proto and the application cannot be reached directly. Set PROXY_IP to its exact IP and run python serve.py (the container default). Keep port 8000 private. Set upload limits and rate limits on sign-in, support, registration and visual search.
4. Run python manage.py check --deploy and python manage.py migrate once as release jobs. Bootstrap the administrator interactively. Test access control, staff decisions, static assets, TLS redirects, database restore and visual search in staging before releasing.
5. HSTS starts at one hour. Include subdomains and preload remain disabled until domain ownership, HTTPS coverage and long-term policy are confirmed. Configure monitoring, MFA for staff at the access gateway, retention, abuse response and audit-log review. Remove demo listings and confirm rights to public media before commercial launch.
