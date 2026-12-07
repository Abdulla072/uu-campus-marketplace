# Render deployment — controlled academic demo

Only deploy with fictional listings and administrator-controlled demo accounts. Public signup is disabled in production. Do not upload student IDs, real contact information, real product photos containing people, or payment details. Real university verification and public moderation are not implemented.

1. Extract this archive into a new folder. Keep your existing local database and passwords private; `.gitignore` excludes local databases, environment secrets and virtual environments.
2. Commit the source to a private GitHub repository. Verify `git status` before committing.
3. In Render, create a PostgreSQL database, and a Python Web Service linked to the repository. Select a plan only after checking its current costs and limits.
4. Configure the service:
   - Build Command: `bash build.sh`
   - Start Command: `gunicorn campus.wsgi:application --bind 0.0.0.0:$PORT`
   - `DJANGO_SETTINGS_MODULE`: `campus.production`
   - `DJANGO_SECRET_KEY`: a unique random secret, stored as an environment variable
   - `DATABASE_URL`: the database's internal connection URL (never commit it)
   - `PYTHON_VERSION`: `3.12.12` (or a supported 3.12 patch release)
   - Render supplies `RENDER_EXTERNAL_HOSTNAME` automatically. For a non-Render host, set `DJANGO_HOST` instead.
5. Deploy and review the build log. The build creates database tables and fictional sample listings; local SQLite is not transferred.
6. For a controlled demo account, have the service administrator use the Render shell (if provided by the selected plan) and `python manage.py createsuperuser --settings=campus.production`; never commit a password. If shell access is not available, keep the hosted demo browse-only until an administrator can provision accounts securely.

Local development remains unchanged: use `requirements.txt`, `python manage.py migrate`, `python manage.py seed_demo`, and `python manage.py runserver`.

Official service instructions: https://render.com/docs/deploy-django
