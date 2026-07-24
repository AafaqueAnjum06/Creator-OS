#!/bin/bash
set -euo pipefail

# Initial Let's Encrypt certificate provisioning
# Requires nginx to be running with port 80 exposed.
#
# Usage:
#   DOMAIN=mydomain.com CERTBOT_EMAIL=admin@mydomain.com ./scripts/init-ssl.sh
#   ./scripts/init-ssl.sh mydomain.com admin@mydomain.com

DOMAIN="${1:-${DOMAIN:-}}"
EMAIL="${2:-${CERTBOT_EMAIL:-}}"

if [ -z "$DOMAIN" ]; then
    echo "Usage: DOMAIN=mydomain.com [CERTBOT_EMAIL=admin@mydomain.com] $0"
    echo "       $0 mydomain.com admin@mydomain.com"
    exit 1
fi

echo "Provisioning SSL certificate for $DOMAIN ..."
echo "Ensure nginx is running: docker compose -f docker-compose.prod.yml up -d nginx"

docker compose --profile manual -f docker-compose.prod.yml run --rm certbot certonly --webroot \
    -w /var/www/certbot \
    -d "$DOMAIN" \
    --non-interactive \
    --agree-tos \
    ${EMAIL:+--email "$EMAIL"}

echo "Stopping temporary certbot container (if any) ..."
docker compose --profile manual -f docker-compose.prod.yml rm -f certbot 2>/dev/null || true

echo "Reloading nginx to pick up new certificates ..."
docker compose -f docker-compose.prod.yml exec nginx nginx -s reload

echo "SSL certificate provisioning complete for $DOMAIN."
echo "Auto-renewal runs every 12 hours via the certbot service."
