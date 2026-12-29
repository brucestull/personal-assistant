#!/bin/sh
# Stop here if a migration fails, instead of serving a half-updated site.
set -e

# The user table comes first, like in the Procfile for Heroku.
python manage.py migrate accounts --noinput
python manage.py migrate --noinput

# "exec" passes the container's stop signal to gunicorn, so it stops cleanly.
# /dev/shm is memory: gunicorn's heartbeat files would be slow on a disk.
exec gunicorn config.wsgi \
    --bind 0.0.0.0:8000 \
    --workers 2 \
    --worker-tmp-dir /dev/shm \
    --no-control-socket \
    --access-logfile -
