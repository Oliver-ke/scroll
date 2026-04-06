#!/bin/sh
set -e

mkdir -p /app/.data

# Restore SQLite from S3 (no-op on first run)
litestream restore -if-replica-exists -o /app/.data/chat.db /app/.data/chat.db

# Start Chainlit under Litestream (replicates WAL to S3 while app runs)
exec litestream replicate -exec "uv run chainlit run app.py --host 0.0.0.0 --port 8000"
