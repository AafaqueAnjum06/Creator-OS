#!/bin/bash
set -euo pipefail

# =============================================================================
# Creator Analytics Assistant V2 — Secret Rotation Guide
# =============================================================================
# Run this script after rotating secrets at each provider to update the local
# .env.production file with new credentials.
#
# Usage: ./scripts/rotate-secrets.sh
# =============================================================================

RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m'

echo "================================================================"
echo " SECRET ROTATION CHECKLIST"
echo "================================================================"
echo ""
echo "Rotate credentials in this order, then update .env.production:"
echo ""

echo -e "${YELLOW}1. Supabase / PostgreSQL${NC}"
echo "   URL: https://app.supabase.com/project/_/settings/database"
echo "   Rotate: DB password → update POSTGRES_PASSWORD"
echo ""

echo -e "${YELLOW}2. JWT Secret Key${NC}"
echo "   Generate: openssl rand -hex 32"
echo "   Update: JWT_SECRET_KEY"
echo ""

echo -e "${YELLOW}3. Session Secret${NC}"
echo "   Generate: openssl rand -hex 32"
echo "   Update: SESSION_SECRET_KEY"
echo ""

echo -e "${YELLOW}4. Google OAuth${NC}"
echo "   URL: https://console.cloud.google.com/apis/credentials"
echo "   Rotate: Client secret → update GOOGLE_CLIENT_SECRET"
echo "   Verify: GOOGLE_CLIENT_ID matches the updated credential"
echo ""

echo -e "${YELLOW}5. NVIDIA API Key (Nemotron + DeepSeek)${NC}"
echo "   URL: https://build.nvidia.com/"
echo "   Rotate: API key → update NEMOTRON_API_KEY and NVIDIA_API_KEY"
echo ""

echo -e "${YELLOW}6. Grok API Key${NC}"
echo "   URL: https://console.x.ai/"
echo "   Rotate: API key → update GROK_API_KEY"
echo ""

echo -e "${YELLOW}7. YouTube Data API Key${NC}"
echo "   URL: https://console.cloud.google.com/apis/credentials"
echo "   Rotate: API key → update YOUTUBE_API_KEY"
echo ""

echo -e "${YELLOW}8. Sentry DSN${NC}"
echo "   URL: https://sentry.io/settings/<org>/projects/<project>/keys/"
echo "   Rotate: DSN → update SENTRY_DSN"
echo ""

echo -e "${YELLOW}9. Webshare Proxy${NC}"
echo "   URL: https://www.webshare.io/user/proxy"
echo "   Rotate: Credentials → update YT_TRANSCRIPT_WEBSHARE_USERNAME/PASSWORD"
echo ""

echo "================================================================"
echo "After rotation:"
echo "  1. Update .env.production with new values"
echo "  2. Run: docker compose down && docker compose up -d"
echo "  3. Run: python -c 'from app.main import app; print(\"OK\")'"
echo "================================================================"
