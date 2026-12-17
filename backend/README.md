# Momento Django API

## Local setup

Local development uses the existing SQLite database at `backend/db.sqlite3`; no PostgreSQL installation or password is needed. To use PostgreSQL later for deployment, set `DATABASE_URL` to your managed database connection string in the hosting provider's environment settings. Django uses PostgreSQL whenever `DATABASE_URL` is set and SQLite when it is absent.

From a terminal, enter the backend folder and run:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The existing Django migrations work with either database. Run `python manage.py migrate` to create/update the schema on whichever database is selected.

## Deploy the frontend on GitHub Pages and API on Render

The frontend remains a static GitHub Pages site. Django runs as a separate Render web service with a PostgreSQL database. A ready-to-use `render.yaml` Blueprint is in the repository root. Push the repository to GitHub, then in Render choose **New > Blueprint**, connect this repository, and apply the Blueprint. It creates a free test API service and a free test Postgres database. Render free databases expire after 30 days and free web services sleep when idle; use paid services and a durable media store before relying on this for real customers.

After Render deploys, copy the API service hostname (for example, `https://momento-api.onrender.com`) and set `DEPLOYED_API_BASE_URL` near the top of `assets/js/layout.js` to `https://YOUR-HOST.onrender.com/api`. Commit and push this change; GitHub Pages will publish the updated frontend. The existing CORS allowlist already includes `https://jassisisodia-byte.github.io`.

The Blueprint supplies `DATABASE_URL`, a generated Django secret, `DJANGO_DEBUG=false`, and the frontend origin. Django automatically adds Render's `RENDER_EXTERNAL_HOSTNAME` to allowed hosts. Set any email delivery credentials in the Render service environment or Developer settings. Render's free web services block SMTP ports 25, 465, and 587, so production email on the free plan needs an email provider/API that sends over HTTPS. Uploaded profile photos, story audio, and photos are stored on the service filesystem in this project; Render's filesystem is temporary, so configure persistent/object storage before depending on uploaded files.

The free web service does not provide a shell. To create an admin account for its database, temporarily set your PowerShell `DATABASE_URL` to the Render database's **external** connection URL, run `python manage.py createsuperuser` from this folder, and then remove the variable with `Remove-Item Env:DATABASE_URL`. Keep that database URL secret. Do not import your local SQLite users or messages unless you deliberately want that data in the live test database.

### Copy existing SQLite records (optional)

If you later want to copy existing local records into PostgreSQL, first export from SQLite. In PowerShell from `backend/`, run:

```powershell
python manage.py dumpdata --natural-foreign --natural-primary -e contenttypes -e auth.permission -o sqlite-data.json
```

Then set `DATABASE_URL` in the deployment environment to your PostgreSQL URL, run `python manage.py migrate`, and import the export with:

```powershell
python manage.py loaddata sqlite-data.json
```

Keep `sqlite-data.json` private because it contains account data, and delete it when the import is complete. Create a new superuser with `python manage.py createsuperuser` if you did not import an existing superuser.

Open `http://127.0.0.1:8000/` for the backend status page, `http://127.0.0.1:8000/admin/` for the admin, and `http://127.0.0.1:8000/api/` for the API endpoint list. The frontend defaults to `http://127.0.0.1:8000/api`; serve the site from `http://127.0.0.1:5500` for local API calls.

Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, and `DJANGO_ALLOWED_HOSTS` in a `.env` file before deployment. The allowed CORS origins in `momento_backend/settings.py` include the local static servers and Momento GitHub Pages origin. Configure the deployed Django host's `ALLOWED_HOSTS`, HTTPS, and production database before going live.

## Authentication and deployment security

The account profile is available at `profile.html` on the static site and `GET/PATCH /api/auth/profile/` in the API. Profile fields and uploaded photos are visible in the Django Admin user record. Photos are limited to 5 MB; users without a photo see the Momento default avatar.

Registration enforces Django's configured password validators and requires email verification for new accounts. Login, registration, recovery, and verification endpoints are rate-limited. API tokens rotate at sign-in and expire after 24 hours; sign-out revokes the current token. Password reset links expire after one hour. Authentication responses are marked `no-store`.

For deployment, set a strong `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, and `DJANGO_ALLOWED_HOSTS` to the backend host. HTTPS redirect, secure session/CSRF cookies, and HSTS are enabled when debug is disabled. Use a production database and HTTPS for the API. The static frontend currently keeps its API token in browser localStorage for compatibility with the existing client integration; protect the site from script injection and use HTTPS.

## Added account and order features

- New signups receive a 24-hour email verification link. Existing accounts keep their current access; verification is required only for accounts created after the verification flow is enabled.
- Password reset emails use Django's single-use reset token. In local development, verification and reset emails appear in the `runserver` terminal. Copy the link into your browser. Set SMTP environment variables from `.env.example` to send real email.
- Authenticated users can record or upload stories, edit/delete them, and see their order history at `dashboard.html` and `orders.html`. The browser recorder requires microphone permission and a secure browser context (localhost is allowed).
- Account export downloads a JSON copy. Account deletion removes profile, stories, media, contact messages, and newsletter subscription, and anonymizes retained order records.
- Checkout uses backend-configured currency and an Admin-managed product catalog. The initial catalog is seeded with the existing products and prices. Add or hide products in `/admin/` → Products; the storefront collections and checkout update from the active catalog. Set display currency in `/developer/` (prices do not convert automatically when currency changes).
- Razorpay Standard Checkout and Stripe Checkout can both be enabled, either individually or together, in `/developer/`. Use test credentials and leave **Test mode** selected while developing. Secrets are encrypted using `MOMENTO_CREDENTIALS_KEY`; set this to a persistent, private value before production, and back it up securely.
- Payment is confirmed on the backend. Razorpay's callback signature and captured payment amount/status are checked; Stripe's hosted session is retrieved from Stripe and checked, and both webhook endpoints verify their provider signatures. Configure webhooks to `https://YOUR-API/api/payments/webhooks/razorpay/` and `https://YOUR-API/api/payments/webhooks/stripe/` respectively. Set `MOMENTO_FRONTEND_URL` to the exact GitHub Pages site base URL (include `/momento-website-github-pages` if the repository site uses that project path) so Stripe returns to the correct orders page.
- Payment endpoints: `GET /api/store/config/`, `POST /api/orders/<id>/payment/`, `POST /api/orders/<id>/payment/verify/` (Razorpay), `POST /api/payments/stripe/confirm/`; provider callbacks are under `/api/payments/webhooks/`.

Apply the new schema with `python manage.py migrate`. For local email testing, keep `MOMENTO_FRONTEND_URL=http://127.0.0.1:5500` and run the static site on port 5500.

## Developer panel and Gmail delivery

Sign in at `/admin/` as a Django superuser, then open `/developer/` or use the Developer settings link in the admin header. The panel uses the same protected superuser account. User creation and password management link to Django Admin.

The panel stores company name/domain/support email and can configure Gmail SMTP. For Gmail, use the Gmail address as both sender and SMTP username and enter a Google App Password, not the normal account password. App Passwords require 2-Step Verification on the Google account. Save settings and send a test email before enabling account email delivery. Once enabled, verification and password-reset emails send through Gmail instead of printing in the terminal.

SMTP credentials are encrypted in the database. In production set a persistent `MOMENTO_CREDENTIALS_KEY` in `.env` (generate with the command shown in `.env.example`) and back it up securely; changing that key requires re-entering the App Password. Do not commit `.env`.

## Shop payments and INR

Run `python manage.py migrate` after updating. Sign in as a Django superuser and open `/admin/` → Products to add, edit, reorder, or hide products. Use the product category to choose its storefront collection or checkout extras/services. In `/developer/`, set store currency; edit each product's actual amount in Products because currency changes do not perform exchange-rate conversion. Add Razorpay test Key ID/Secret and a webhook secret, and/or Stripe test publishable/secret keys and webhook signing secret. Enable the provider checkbox only after all credentials are entered, then save. If both providers are enabled, checkout lets the customer select either one. Keys with a mode prefix that does not match the selected Test/Live setting are rejected. Live mode can collect real charges; do not switch until you have reviewed prices, shipping, returns/refunds, and provider account setup.

Stripe hosted checkout requires `MOMENTO_FRONTEND_URL` to be the GitHub Pages site URL, not the API URL. The Render Blueprint currently supplies the organization root; for a project site, update it to `https://jassisisodia-byte.github.io/momento-website-github-pages` in the Render service environment. Configure the provider webhook URLs above and copy each provider's webhook signing secret into the panel. Use the provider's test dashboard credentials for local trials. Do not paste secret keys into chat or commit them to GitHub.

## Open the local site on a phone

The current development Wi-Fi address is configured in the ignored local `.env` file as `MOMENTO_LAN_HOST=192.168.1.5`. Start Django from `backend/` with `python manage.py runserver 0.0.0.0:8000`. In another terminal, from the project root, run `python -m http.server 5500 --bind 0.0.0.0`. Open `http://192.168.1.5:5500/` on a phone connected to the same Wi-Fi. The frontend will automatically call the API at `http://192.168.1.5:8000/api`. If the computer's Wi-Fi address changes, update `MOMENTO_LAN_HOST` in `backend/.env` and restart Django. Allow Python through Windows Firewall on the Private network if prompted.
