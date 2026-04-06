#!/bin/sh
set -e

mkdir -p /app/.data /etc/caddy

# Restore SQLite from S3 (no-op on first run)
litestream restore -if-replica-exists -o /app/.data/chat.db /app/.data/chat.db

# Generate self-signed TLS cert valid for any IP
openssl req -x509 -newkey rsa:2048 -nodes \
    -keyout /etc/caddy/key.pem -out /etc/caddy/cert.pem \
    -days 365 -subj "/CN=scroll" \
    -addext "subjectAltName=IP:0.0.0.0,IP:127.0.0.1" 2>/dev/null

# Start Caddy TLS reverse proxy (443 -> 8000) in background
caddy start --config /etc/caddy/Caddyfile

# Start Chainlit under Litestream (bound to localhost, only Caddy accesses it)
exec litestream replicate -exec "uv run chainlit run app.py --host 127.0.0.1 --port 8000"
