#!/bin/bash
set -e

case "$1" in
    web)
        exec uvicorn app.main:app --host 0.0.0.0 --port 8000
        ;;
    worker)
        exec celery -A app.tasks worker --loglevel=info --concurrency=2
        ;;
    cli)
        shift
        exec python -m app.cli "$@"
        ;;
    *)
        echo "Usage: $0 {web|worker|cli} [args...]"
        exit 1
esac
