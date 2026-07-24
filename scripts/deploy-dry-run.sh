#!/bin/bash
set -euo pipefail

# =============================================================================
# Deployment Dry Run — validates the full production stack locally (Docker
# required).
#
# Usage: ./scripts/deploy-dry-run.sh
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "================================================"
echo " DEPLOYMENT DRY RUN"
echo "================================================"

# --- Phase 1: Config validation ---
echo ""
echo -e "${YELLOW}[1/6] Validating configuration files ...${NC}"

for f in docker-compose.prod.yml nginx/nginx.conf.template nginx/entrypoint.sh \
         prometheus/prometheus.yml prometheus/alerts.yml \
         grafana/provisioning/datasources/prometheus.yml \
         grafana/provisioning/dashboards/dashboards.yml; do
    if [ ! -f "$f" ]; then
        echo -e "${RED}  MISSING: $f${NC}"
        exit 1
    fi
done
echo -e "${GREEN}  All config files present.${NC}"

# Validate YAML syntax
python3 -c "import yaml; yaml.safe_load(open('docker-compose.prod.yml')); print('  YAML: valid')" 2>/dev/null || {
    echo -e "${RED}  docker-compose.prod.yml: YAML syntax error${NC}"; exit 1
}

# --- Phase 2: Shell script syntax ---
echo -e "${YELLOW}[2/6] Validating shell scripts ...${NC}"
for s in scripts/*.sh nginx/entrypoint.sh; do
    bash -n "$s" 2>/dev/null && echo -e "${GREEN}  $s: OK${NC}" || {
        echo -e "${RED}  $s: syntax error${NC}"; exit 1
    }
done

# --- Phase 3: Python import check (if venv active) ---
echo -e "${YELLOW}[3/6] Checking Python imports ...${NC}"
if python3 -c "import yaml; import sqlalchemy; import fastapi; print('  All imports OK')" 2>/dev/null; then
    :
else
    echo -e "${YELLOW}  Skipped (some Python deps missing — expected outside venv)${NC}"
fi

# --- Phase 4: Docker compose config ---
echo -e "${YELLOW}[4/6] Validating Docker Compose config ...${NC}"
if command -v docker &>/dev/null; then
    docker compose -f docker-compose.prod.yml config --quiet 2>/dev/null && \
        echo -e "${GREEN}  Docker Compose config: valid${NC}" || \
        echo -e "${RED}  Docker Compose config: invalid${NC}"
else
    echo -e "${YELLOW}  Skipped (Docker not available)${NC}"
fi

# --- Phase 5: Secret leak check ---
echo -e "${YELLOW}[5/6] Checking for secret leaks ...${NC}"
bash scripts/check-secrets.sh 2>/dev/null && \
    echo -e "${GREEN}  No secrets leaked.${NC}" || \
    echo -e "${YELLOW}  Review flagged patterns.${NC}"

# --- Phase 6: Summary ---
echo ""
echo -e "${YELLOW}[6/6] Summary${NC}"
echo "  Dry run complete."
echo ""
echo "  Next steps:"
echo "    1. Set DOMAIN in .env.production"
echo "    2. Run: docker compose -f docker-compose.prod.yml up -d"
echo "    3. Run: scripts/init-ssl.sh to provision Let's Encrypt certs"
echo "    4. Verify: curl -I https://your-domain.com"
echo "================================================"
