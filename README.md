# Business Hub

Phase 2 development build for interior designers. Django 5.2, Python 3.12, SQLite and Pillow.

## Local setup (Windows PowerShell)

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python manage.py migrate
    .venv\Scripts\python manage.py test
    .venv\Scripts\python manage.py runserver

Open http://127.0.0.1:8000/ and create an account. Use Designer studio to publish a portfolio. Copy its profile link into another browser with a second account to send an enquiry. Open Enquiries as the studio owner to view it. Sample studios use fictional details and Unsplash demonstration photos and only support local drafts.

## Data and release boundaries

Profiles and compressed photos are public on this server. Private enquiries are stored in db.sqlite3 alongside accounts and photos. Back it up separately. Never commit the database. Saved studios remain browser-local. Search estimates distances between Hyderabad locality centres.

Local development defaults to DEBUG. Before hosting, set BUSINESSHUB_SECRET to a private random key and BUSINESSHUB_HOSTS to comma-separated allowed hosts, serve collected static assets, use HTTPS and a production WSGI or ASGI server. Run manage.py check --deploy. Add request limits, abuse controls, account recovery, moderation, managed media storage and tested backup recovery before a public pilot. No cloud deployment is configured here.
