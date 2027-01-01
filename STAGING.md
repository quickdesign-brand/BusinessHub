# Phase 9 staging

The local development server uses SQLite and an in-memory email backend. No gateway credentials are required for local tests. Use a dedicated HTTPS environment for sandbox checkout. Do not copy production data into staging.

1. Install requirements-prod.txt, run python setup_vision.py and follow DEPLOYMENT.md for PostgreSQL TLS, static assets and the private HTTPS proxy. Use a separate staging secret, a staging-only hostname and a database name ending in _staging.
2. Set DJANGO_SETTINGS_MODULE=hub.staging for **all** management commands and the web process. Leave ENABLE_SMTP unset. The staging process uses in-memory email and does not deliver confirmation links. The email workflow is exercised using the automated test outbox.
3. For optional gateway testing, configure RAZORPAY_TEST_KEY_ID, RAZORPAY_TEST_SECRET and RAZORPAY_TEST_WEBHOOK in the host secret manager. Use a separate Razorpay test account or sandbox. Configure payment.captured at /plans/webhook/ and enable automatic capture. Use HTTPS. Never put secrets in Git.
4. Run python manage.py check --deploy and python manage.py migrate with the staging settings. Start python serve.py on a private network. No public DNS changes are required to run local checks. A reachable HTTPS webhook is required for remote event tests.
5. Test a studio owner in /plans/. Pro is an illustrative INR 499 and Business INR 1,499 per 30 days. Both are manually renewed after expiry. Existing features remain free. Pro adds monthly collections and Business adds CSV. Access requires verified capture. These orders pay for platform access only. Customer invoice payments remain manual.
6. Before any paid release, validate a full sandbox order, callback, webhook retry, refund handling, failed and duplicate orders, reconciliation, monitoring and commercial terms. Refunds and automated recurring billing are outside this staging build.

Local QA: python manage.py test and python browser_checks/phase9.py with Chrome and Playwright. The tests mock successful gateway responses and use the installed SDK to reject invalid signatures. They never charge a card or deliver email.
