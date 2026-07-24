#!/bin/sh
set -e

DOMAIN="${DOMAIN:-localhost}"

envsubst '${DOMAIN}' < /etc/nginx/nginx.conf.template > /etc/nginx/nginx.conf

CERT_DIR="/etc/letsencrypt/live/${DOMAIN}"
if [ ! -f "${CERT_DIR}/fullchain.pem" ]; then
    echo "[entrypoint] No SSL certificates found for ${DOMAIN}. Generating self-signed fallback..."
    mkdir -p "${CERT_DIR}"
    openssl req -x509 -nodes -days 30 -newkey rsa:2048 \
        -keyout "${CERT_DIR}/privkey.pem" \
        -out "${CERT_DIR}/fullchain.pem" \
        -subj "/CN=${DOMAIN}"
    echo "[entrypoint] Self-signed fallback generated for ${DOMAIN}."
fi

exec nginx -g "daemon off;"
