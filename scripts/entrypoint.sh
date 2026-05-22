#!/bin/bash
set -e
case "$1" in
    web) exec uvicorn app.main:app --host 0.0.0.0 --port 8000 ;;
    worker) exec celery -A app.tasks worker --loglevel=info --concurrency=2 ;;
    beat) exec celery -A app.cleanup beat --loglevel=info ;;
    *) echo "Usage: $0 {web|worker|beat}" && exit 1 ;;
esac
