#!/bin/sh
# Bring the database up to date, then start whatever command was given.
# Safe to run on every start: alembic does nothing when the database is already current.
set -e

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    echo "Running database migrations..."
    alembic upgrade head
fi

exec "$@"
