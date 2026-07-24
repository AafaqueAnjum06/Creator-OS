#!/bin/bash
set -euo pipefail

# =============================================================================
# Creator OS — Post-Deployment Smoke Tests
#
# Verifies every critical path after a deployment.
# Usage:
#   ./scripts/smoke-test.sh                     # test localhost
#   BASE_URL=https://yourdomain.com ./scripts/smoke-test.sh
#   SKIP_SSL=1 ./scripts/smoke-test.sh          # skip SSL verification
#
# Exits with 0 if all tests pass, 1 on any failure.
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

BASE_URL="${BASE_URL:-http://localhost:8000}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:3000}"
SKIP_SSL="${SKIP_SSL:-0}"
FAILURES=0
START_TIME=$(date +%s)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

if docker compose version >/dev/null 2>&1; then
    COMPOSE="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
    COMPOSE="docker-compose"
fi

COMPOSE_FILE="docker-compose.prod.yml"

log()   { echo -e "${GREEN}[PASS]${NC} $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $*" >&2; }
fail()  { echo -e "${RED}[FAIL]${NC} $*" >&2; FAILURES=$((FAILURES + 1)); }
header() {
    echo -e "\n${BLUE}────────────────────────────────────────────────────────────────${NC}"
    echo -e "${BLUE}  $*${NC}"
    echo -e "${BLUE}────────────────────────────────────────────────────────────────${NC}"
}

check_http() {
    local url="$1"
    local label="${2:-$url}"
    local expect_status="${3:-200}"

    local status
    status=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 "$url" 2>/dev/null || echo "000")

    if [ "$status" = "$expect_status" ] || { [ "$expect_status" = "2xx" ] && [ "${status:0:1}" = "2" ]; }; then
        log "$label (HTTP $status)"
        return 0
    else
        fail "$label — expected $expect_status, got $status"
        return 1
    fi
}

check_json() {
    local url="$1"
    local label="$2"
    local jq_filter="$3"
    local expected="$4"

    local result
    result=$(curl -sf --max-time 10 "$url" 2>/dev/null | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    val = $(echo "data$jq_filter" | sed 's/^data//')
    print(val)
except:
    print('__parse_error__')
" 2>/dev/null || echo "__unreachable__")

    if [ "$result" = "$expected" ]; then
        log "$label ($result)"
        return 0
    else
        fail "$label — expected '$expected', got '$result'"
        return 1
    fi
}

# =============================================================================
# Health Checks
# =============================================================================
header "1. API Health"

check_http "$BASE_URL/api/v1/health" "Health endpoint"
check_json "$BASE_URL/api/v1/health" "Health status" "[\"status\"]" "healthy"

# =============================================================================
# Database
# =============================================================================
header "2. Database"

DB_OK=$(curl -sf "$BASE_URL/api/v1/health" 2>/dev/null | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    print(d.get('database', d.get('db', 'unknown')))
except:
    print('error')
" 2>/dev/null || echo "unreachable")
if [ "$DB_OK" = "ok" ] || [ "$DB_OK" = "healthy" ] || [ "$DB_OK" = "connected" ]; then
    log "Database: $DB_OK"
else
    fail "Database status: $DB_OK"
fi

# =============================================================================
# Redis
# =============================================================================
header "3. Redis"

REDIS_OK=$(curl -sf "$BASE_URL/api/v1/health" 2>/dev/null | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    print(d.get('redis', 'unknown'))
except:
    print('error')
" 2>/dev/null || echo "unreachable")
if [ "$REDIS_OK" = "ok" ] || [ "$REDIS_OK" = "healthy" ] || [ "$REDIS_OK" = "connected" ]; then
    log "Redis: $REDIS_OK"
else
    fail "Redis status: $REDIS_OK"
fi

# =============================================================================
# Celery
# =============================================================================
header "4. Celery"

CELERY_OK=$(curl -sf "$BASE_URL/api/v1/health" 2>/dev/null | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    print(d.get('celery', 'unknown'))
except:
    print('error')
" 2>/dev/null || echo "unreachable")
if [ "$CELERY_OK" = "ok" ] || [ "$CELERY_OK" = "healthy" ]; then
    log "Celery: $CELERY_OK"
else
    warn "Celery status: $CELERY_OK (check workers)"
fi

# =============================================================================
# Frontend
# =============================================================================
header "5. Frontend"

check_http "$FRONTEND_URL/" "Frontend landing page" "2xx"

# =============================================================================
# Nginx
# =============================================================================
header "6. Nginx"

if command -v $COMPOSE >/dev/null 2>&1 && [ -f "$COMPOSE_FILE" ]; then
    NGINX_TEST=$($COMPOSE -f "$COMPOSE_FILE" exec -T nginx nginx -t 2>&1 || echo "failed")
    if [[ "$NGINX_TEST" == *"successful"* ]]; then
        log "Nginx configuration: valid"
    else
        fail "Nginx configuration: invalid"
        echo "  $NGINX_TEST"
    fi
else
    warn "Docker Compose not available — skipping nginx config test"
fi

# =============================================================================
# API Endpoints
# =============================================================================
header "7. API Endpoints"

check_http "$BASE_URL/docs" "OpenAPI docs" "2xx"
check_http "$BASE_URL/openapi.json" "OpenAPI schema" "2xx"

# =============================================================================
# Prometheus Metrics
# =============================================================================
header "8. Metrics"

check_http "$BASE_URL/metrics" "Prometheus metrics endpoint" "2xx"

# =============================================================================
# SSL (if applicable)
# =============================================================================
header "9. SSL"

if [ "$SKIP_SSL" != "1" ] && [[ "$BASE_URL" == https://* ]]; then
    SSL_INFO=$(curl -sI --max-time 10 "$BASE_URL/api/v1/health" 2>/dev/null | grep -i "strict-transport-security" || echo "")
    if [ -n "$SSL_INFO" ]; then
        log "HSTS header present: ${SSL_INFO%%$'\n'*}"
    else
        warn "HSTS header not detected"
    fi

    CERT_EXPIRY=$(curl -sI --max-time 10 "$BASE_URL" 2>/dev/null | python3 -c "
import sys
for line in sys.stdin:
    if 'expire' in line.lower():
        print(line.strip())
" 2>/dev/null || echo "not checked")
else
    log "SSL check skipped (http:// or SKIP_SSL=1)"
fi

# =============================================================================
# Docker Container Status
# =============================================================================
header "10. Docker Containers"

if command -v $COMPOSE >/dev/null 2>&1 && [ -f "$COMPOSE_FILE" ]; then
    $COMPOSE -f "$COMPOSE_FILE" ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}' 2>/dev/null || \
        warn "Cannot list containers"
else
    warn "Docker Compose not available — skipping container checks"
fi

# =============================================================================
# Summary
# =============================================================================
DURATION=$(( $(date +%s) - START_TIME ))
echo ""
echo "════════════════════════════════════════════════════════════"
if [ "$FAILURES" -eq 0 ]; then
    echo -e "${GREEN}  ALL SMOKE TESTS PASSED (${DURATION}s)${NC}"
    exit 0
else
    echo -e "${RED}  ${FAILURES} SMOKE TEST(S) FAILED (${DURATION}s)${NC}"
    echo -e "${YELLOW}  Review failures above${NC}"
    exit 1
fi
echo "════════════════════════════════════════════════════════════"
