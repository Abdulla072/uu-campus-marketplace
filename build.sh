#!/usr/bin/env bash
set -euo pipefail
python -m pip install -r requirements-production.txt
python manage.py collectstatic --noinput --settings=campus.production
python manage.py migrate --noinput --settings=campus.production
python manage.py seed_demo --settings=campus.production
