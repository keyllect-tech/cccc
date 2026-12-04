#!/bin/sh

# Exit immediately if a command exits with a non-zero status.
set -e

echo "Waiting for database..."
# Simple check for database readiness (optional for SQLite, but good for Postgres)

echo "Running migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput

# Create a superuser only when explicitly configured; never reset an existing account.
if [ -n "${ADMIN_USER:-}" ] && [ -n "${ADMIN_PASSWORD:-}" ]; then
    echo "Checking configured Django administrator..."
    python manage.py shell <<'PY'
import os
from django.contrib.auth import get_user_model

User = get_user_model()
username = os.environ["ADMIN_USER"]
if User.objects.filter(username=username).exists():
    print("Administrator already exists; credentials and permissions left unchanged.")
else:
    User.objects.create_superuser(
        username,
        os.environ.get("ADMIN_EMAIL", ""),
        os.environ["ADMIN_PASSWORD"],
    )
    print("Configured administrator created.")
PY
fi

echo "Starting server on port ${PORT:-8000}..."
exec gunicorn core.wsgi:application --bind 0.0.0.0:${PORT:-8000}
