# Campus Marketplace — Integrated local demo

For hosted academic demonstration configuration, see `DEPLOY.md`. Public registration is disabled in the production settings.

Local academic demo for permitted student essentials. No real student data, university verification, payment, or live messaging. Do not deploy this development configuration publicly.

## Run

```sh
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py test
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Register a fictional demo account using a unique demo password. Admin moderation: create a local superuser (`python manage.py createsuperuser`) and visit `/admin/`. Listings must be approved before public browsing.

API routes under `/api/`: session (GET), register/login/logout (POST), products (GET/POST), products/<id> (GET/PATCH/DELETE), wishlist (GET/POST toggle), requests (GET/POST), reports (POST).

Additional API routes: profile (GET/PATCH), requests/<id> (PATCH), demo-messages/<product-id> (GET/POST). Demo messages are private preset drafts, never delivered to another user. Request buyers can cancel pending requests; sellers can accept or decline them.

The frontend uses session-authenticated Django API calls and SQLite. Upload one optional PNG, JPEG or WebP photo (up to 1 MB) on the sell or edit form. Images are normalized to JPEG, resized and stored in SQLite; replace or remove an image on edit. Use product-only photos without identifying details. Images for unapproved listings are visible only to their owner. Real verification, live messaging and online payments are not implemented. The API is for fictional local demo accounts only.

Optional DOM smoke tests: install Node.js compatible with jsdom 31, run `npm install` and `npm test`. These tests use mocked API responses; Django's separate tests exercise the real API. Run `python manage.py test marketplace.http_tests` for live HTTP integration. For an optional real browser test, install Playwright (`pip install playwright`, `playwright install chromium`), then run `python manage.py test marketplace.browser_tests`. Browser testing requires an installed compatible browser.
