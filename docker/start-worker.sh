#!/bin/sh
# Runs the background jobs, and the timer ("beat") that starts the scheduled ones.
# Never run two of these on the same data, or every scheduled email goes out twice.
exec celery -A config worker \
    --beat \
    --scheduler django_celery_beat.schedulers:DatabaseScheduler \
    --concurrency 2 \
    --loglevel info
