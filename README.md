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

## Phase 3

Use the location menu for optional browser GPS on localhost or HTTPS. Coordinates stay in the browser. Distances use studio locality centres.

Open Enquiries to reply privately or request a 30-minute consultation in IST within 90 days. Refresh to see new replies. Designers confirm or decline from the thread. Either party can cancel. Confirmed slots are unique per studio and per customer. After the appointment ends the designer can mark it complete. Customers can publish or update one review per studio after that step. Reviews describe consultations and do not verify installation work.

Existing installations should run manage.py migrate and restart the web process.

## Phase 4

Run manage.py migrate and restart Django. Map view uses locally bundled Leaflet 1.9.4 and fetches OpenStreetMap tiles on opening. Markers group results by approximate locality. For production, provision tile capacity appropriate for traffic. No precise customer coordinates are placed on the map.

Signed-in pages check unread conversations every 15 seconds. Open threads check replies every five seconds. Polling pauses in hidden tabs. Existing incoming messages start unread after migration. Opening a thread acknowledges incoming messages up to the displayed reply ID. No external push or email is sent.

Run python manage.py test for backend tests. With Chrome and Playwright installed in the development environment, run python browser_checks/phase4.py from the project root for a two-session browser test using a temporary test database.

## Phase 5

After migrating, sign in with a published studio and open /business/. Each incoming enquiry becomes a lead. Due and overdue follow-ups are shown in the dashboard, with no external delivery. Progress and milestone details appear in the conversation for active and completed projects. Notes stay private.

Issue an itemized INR quotation from the lead. Printing supports saving a PDF through the browser. The customer opens it from their conversation. A new issue replaces any pending quote. Acceptance starts the project and locks further offers on that enquiry. Accepted value is not payment received. Run python browser_checks/phase5.py for the desktop and mobile acceptance flow.

## Phase 6

After installing requirements, run python setup_vision.py before starting Django. This downloads the checksum-pinned SqueezeNet 1.1 ONNX model from the ONNX Model Zoo. Restart after installation. Without the weights the feature extractor uses a coarse colour grid. Apply migrations with python manage.py migrate.

Studio uploads append up to 25 photos per batch. Use /library/ to correct suggested rooms, remove selected photos and create or revoke links. Room links update automatically. Revocation disables the collection page only. Individual portfolio photos remain public.

At /discover/ reference images are processed on the app server without adding them to the database. Results combine SqueezeNet output similarity, spatial colour patterns and optional style preferences. The preference checkbox sends up to 100 saved studio IDs to this server. Room suggestions use nearest neighbours from 13 demonstration images and are experimental. Search scans the portfolio and returns up to 36 results. Run python browser_checks/phase6.py with Chrome, Playwright and the model installed.

## Phase 7

Run python manage.py migrate and restart Django. In Team, the studio owner grants or updates access by exact registered username. Managers control tasks for their studio. Members see only their assignments. Removing access unassigns their existing tasks. Group tasks by project and milestone name. Task completion is independent of customer-visible project progress.

From an accepted quotation, the owner can issue one printable invoice with a due date. The customer can open it in the conversation. Record offline receipts using unique customer-visible references. Business shows recorded collections, outstanding and overdue amounts, the share collected and late tasks. No money is transferred. Invoices are basic commercial records without tax calculation, refunds or correction workflows. Test the end-to-end flow with python browser_checks/phase7.py.

## Phase 8

See [operations and staging setup](DEPLOYMENT.md) for administrator creation, permissions and cloud requirements. Open /support/ for private cases. Run python browser_checks/phase8.py to test a verification request in an isolated database.

## Phase 9

See [staging instructions](STAGING.md). Open /plans/ for test subscriptions, /reports/ for premium analytics and /alerts/ to manage email preferences.
