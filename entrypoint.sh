#!/bin/bash
set -e

# Run migrations
alembic upgrade head

# Start the appropriate service
if [ "$1" = "api" ]; then
    exec uvicorn src.main:app --host 0.0.0.0 --port 8000
elif [ "$1" = "consumer" ]; then
    exec python -m src.consumers.payment_consumer
else
    exec "$@"
fi