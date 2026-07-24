#!/bin/bash
set -euo pipefail

# Renew all Let's Encrypt certificates and reload nginx
# Can be run manually or via cron for extra assurance.
#
# Usage: ./scripts/renew-ssl.sh

echo "Checking certificate renewals ..."
docker compose --profile manual -f docker-compose.prod.yml run --rm certbot renew --quiet

echo "Reloading nginx ..."
docker compose -f docker-compose.prod.yml exec nginx nginx -s reload || true

echo "Certificate renewal check complete."
