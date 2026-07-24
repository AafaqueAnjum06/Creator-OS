#!/bin/bash
set -euo pipefail

# =============================================================================
# Creator OS — Production Deployment Script
#
# Usage:
#   ./scripts/deploy-production.sh              # deploy latest
#   ./scripts/deploy-production.sh v1.2.3       # deploy specific tag
#   DRY_RUN=1 ./scripts/deploy-production.sh    # validate only
#
# Requirements:
#   - Docker + Docker Compose
#   - Git
#   - jq (for health check JSON parsing)
#   - .env.production configured with valid secrets
#
# Environment variables (set in .env.production):
#   DOMAIN, FRONTEND_URL, BACKEND_URL, NEXT_PUBLIC_API_URL
#   POSTGRES_*, JWT_*, GOOGLE_*, NVIDIA_*, GROK_*
#
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
DRY_RUN="${DRY_RUN:-0}"
START_TIME=$(date +%s)

cd "$PROJECT_DIR"

log()  { echo -e "${GREEN}[$(date +%H:%M:%S)]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*" >&2; }
fail() { echo -e "${RED}[FAIL]${NC} $*" >&2; exit 1; }
step() { echo -e "\n${BLUE}════════════════════════════════════════════════════════════${NC}"; echo -e "${BLUE}  $*${NC}"; echo -e "${BLUE}════════════════════════════════════════════════════════════${NC}"; }

# --- Pre-flight checks ---
preflight() {
    step "[1/8] Pre-flight checks"

    # Required tools
    for cmd in docker git curl; do
        command -v "$cmd" >/dev/null 2>&1 || fail "$cmd is required but not installed"
    done
    log "Required tools: OK"

    # Docker daemon
    docker info >/dev/null 2>&1 || fail "Docker daemon is not running"
    log "Docker daemon: OK"

    # Docker Compose (v2 plugin or standalone)
    if docker compose version >/dev/null 2>&1; then
        COMPOSE="docker compose"
    elif command -v docker-compose >/dev/null 2>&1; then
        COMPOSE="docker-compose"
    else
        fail "Docker Compose is not installed"
    fi
    log "Docker Compose: $COMPOSE"

    # .env.production
    if [ ! -f .env.production ]; then
        fail ".env.production not found. Copy .env.production.example to .env.production and configure it."
    fi
    log ".env.production: found"

    # DOMAIN
    DOMAIN="${DOMAIN:-$(grep -oP '^DOMAIN=\K.*' .env.production 2>/dev/null || echo '')}"
    if [ -z "$DOMAIN" ]; then
        warn "DOMAIN not set in .env.production — will use localhost"
        DOMAIN="localhost"
    fi
    log "Domain: $DOMAIN"

    # jq (optional, for health checks)
    if command -v jq >/dev/null 2>&1; then
        HAS_JQ=true
    else
        warn "jq not installed — health check output will be raw"
        HAS_JQ=false
    fi
}

# --- Git state validation ---
validate_git() {
    step "[2/8] Git state validation"

    # Check for uncommitted changes
    if [ -n "$(git status --porcelain)" ]; then
        warn "Uncommitted changes detected:"
        git status --short
        echo ""
        read -rp "Continue with uncommitted changes? [y/N] " REPLY
        if [[ ! "$REPLY" =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi

    # Check we're on a deployable branch
    BRANCH=$(git rev-parse --abbrev-ref HEAD)
    if [ "$BRANCH" != "main" ] && [[ ! "$BRANCH" =~ ^release/ ]]; then
        warn "Not on main or release/* branch (current: $BRANCH)"
        read -rp "Continue anyway? [y/N] " REPLY
        if [[ ! "$REPLY" =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
    log "Branch: $BRANCH"

    # Tag handling
    if [ $# -ge 1 ]; then
        TAG="$1"
        if ! git rev-parse "$TAG" >/dev/null 2>&1; then
            fail "Tag '$TAG' does not exist locally"
        fi
        log "Deploying tag: $TAG"
    else
        TAG=""
        log "Deploying current HEAD ($(git rev-parse --short HEAD))"
    fi
}

# --- Configuration validation ---
validate_config() {
    step "[3/8] Configuration validation"

    # Check critical files
    for f in docker-compose.prod.yml \
              nginx/nginx.conf.template \
              nginx/entrypoint.sh \
              prometheus/prometheus.yml \
              prometheus/alerts.yml \
              grafana/provisioning/datasources/prometheus.yml \
              grafana/provisioning/dashboards/dashboards.yml; do
        if [ ! -f "$f" ]; then
            fail "Missing required file: $f"
        fi
    done
    log "Required files: OK"

    # YAML syntax
    python3 -c "
import yaml, sys
try:
    yaml.safe_load(open('docker-compose.prod.yml'))
    print('  YAML: valid')
except Exception as e:
    print(f'  YAML error: {e}')
    sys.exit(1)
" 2>/dev/null || fail "docker-compose.prod.yml YAML syntax error"
    log "Docker Compose YAML: valid"

    # Shell syntax
    for s in scripts/*.sh nginx/entrypoint.sh; do
        [ -f "$s" ] || continue
        bash -n "$s" 2>/dev/null || fail "Shell syntax error in $s"
    done
    log "Shell scripts: syntax OK"

    # Docker Compose config
    $COMPOSE -f docker-compose.prod.yml config --quiet 2>/dev/null || \
        fail "Docker Compose configuration is invalid"
    log "Docker Compose config: valid"

    # Required env vars
    local required_vars=(
        "POSTGRES_DB" "POSTGRES_USER" "POSTGRES_PASSWORD"
        "JWT_SECRET_KEY" "JWT_ALGORITHM"
        "GOOGLE_CLIENT_ID" "GOOGLE_CLIENT_SECRET"
        "NEXT_PUBLIC_API_URL" "NEXT_PUBLIC_POSTHOG_HOST"
    )
    local missing=()
    for var in "${required_vars[@]}"; do
        val=$(grep -oP "^${var}=\K.*" .env.production 2>/dev/null || echo "")
        if [ -z "$val" ] || [[ "$val" == your-* ]] || [[ "$val" == phc_*placeholder* ]]; then
            missing+=("$var")
        fi
    done
    if [ ${#missing[@]} -gt 0 ]; then
        fail "Missing or placeholder env vars in .env.production: ${missing[*]}"
    fi
    log "Required env vars: OK"
}

# --- Build images ---
build_images() {
    step "[4/8] Building Docker images"

    # Load env vars for build args
    source <(grep -E '^(NEXT_PUBLIC_API_URL|NEXT_PUBLIC_POSTHOG_KEY|NEXT_PUBLIC_POSTHOG_HOST)=' .env.production)

    log "Building backend image..."
    $COMPOSE -f docker-compose.prod.yml build backend
    log "Backend: built"

    log "Building frontend image..."
    $COMPOSE -f docker-compose.prod.yml build \
        --build-arg NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL}" \
        --build-arg NEXT_PUBLIC_POSTHOG_KEY="${NEXT_PUBLIC_POSTHOG_KEY}" \
        --build-arg NEXT_PUBLIC_POSTHOG_HOST="${NEXT_PUBLIC_POSTHOG_HOST:-https://app.posthog.com}" \
        frontend
    log "Frontend: built"

    log "Building celery worker image..."
    $COMPOSE -f docker-compose.prod.yml build celery-worker
    log "Celery worker: built"

    log "Building celery beat image..."
    $COMPOSE -f docker-compose.prod.yml build celery-beat
    log "Celery beat: built"
}

# --- Security scan ---
security_scan() {
    step "[5/8] Security scan"

    # Check for leaked secrets
    if [ -f scripts/check-secrets.sh ]; then
        bash scripts/check-secrets.sh 2>/dev/null && \
            log "Secret leak check: passed" || \
            warn "Secret leak check flagged items — review before deploying"
    fi

    # Check Dockerfile for common issues
    python3 -c "
import re

with open('Dockerfile') as f:
    content = f.read()

issues = []
if 'RUN pip install' in content and '--no-cache-dir' not in content:
    issues.append('pip install missing --no-cache-dir')
if 'USER root' in content or 'USER root' in content.split('USER')[0:1]:
    issues.append('Running as root')

if issues:
    print('  Dockerfile issues:', ', '.join(issues))
else:
    print('  Dockerfile: OK')
" 2>/dev/null || true
    log "Security scan: complete"
}

# --- Database migration ---
run_migration() {
    step "[6/8] Database migration"

    # Start dependencies
    $COMPOSE -f docker-compose.prod.yml up -d postgres redis
    log "Waiting for PostgreSQL..."
    $COMPOSE -f docker-compose.prod.yml exec -T postgres pg_isready -U "${POSTGRES_USER:-postgres}" -t 30 || \
        fail "PostgreSQL did not become healthy"

    log "Running Alembic migrations..."
    $COMPOSE -f docker-compose.prod.yml run --rm --no-deps backend alembic upgrade head
    log "Migrations: applied"
}

# --- Deploy stack ---
deploy_stack() {
    step "[7/8] Deploying production stack"

    log "Starting all services..."
    $COMPOSE -f docker-compose.prod.yml up -d --remove-orphans
    log "All services started"

    # Wait for health checks
    log "Waiting for services to become healthy..."
    sleep 20

    # Check each service
    local services=("postgres" "redis" "backend" "frontend" "celery-worker" "nginx")
    for svc in "${services[@]}"; do
        local status
        status=$($COMPOSE -f docker-compose.prod.yml ps --format '{{.Status}}' "$svc" 2>/dev/null || echo "unknown")
        if [[ "$status" == *"healthy"* ]] || [[ "$status" == *"up"* ]]; then
            log "  $svc: $status"
        else
            warn "  $svc: $status (may not be healthy)"
        fi
    done
}

# --- Verification ---
verify_deployment() {
    step "[8/8] Deployment verification"

    local failures=0

    # 1. Health endpoint
    log "Checking /api/v1/health ..."
    HEALTH=$(curl -sf http://localhost:8000/api/v1/health 2>/dev/null || echo "")
    if [ -n "$HEALTH" ]; then
        if [ "$HAS_JQ" = true ]; then
            echo "$HEALTH" | jq . 2>/dev/null || echo "$HEALTH"
        else
            echo "  $HEALTH"
        fi
        log "Health check: PASSED"
    else
        warn "Health check: FAILED (endpoint unreachable)"
        failures=$((failures + 1))
    fi

    # 2. Frontend
    log "Checking frontend ..."
    FRONTEND=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/ 2>/dev/null || echo "000")
    if [ "$FRONTEND" = "200" ] || [ "$FRONTEND" = "301" ] || [ "$FRONTEND" = "302" ]; then
        log "Frontend: PASSED (HTTP $FRONTEND)"
    else
        warn "Frontend: FAILED (HTTP $FRONTEND)"
        failures=$((failures + 1))
    fi

    # 3. Nginx
    log "Checking nginx configuration ..."
    NGINX_CHECK=$($COMPOSE -f docker-compose.prod.yml exec -T nginx nginx -t 2>&1 || echo "failed")
    if [[ "$NGINX_CHECK" == *"successful"* ]]; then
        log "Nginx config: PASSED"
    else
        warn "Nginx config: FAILED"
        failures=$((failures + 1))
    fi

    # 4. Celery
    log "Checking Celery workers ..."
    CELERY_PING=$($COMPOSE -f docker-compose.prod.yml exec -T celery-worker celery -A app.tasks.celery_app inspect ping 2>/dev/null || echo "failed")
    if [[ "$CELERY_PING" != "failed" ]]; then
        log "Celery: PASSED"
    else
        warn "Celery: FAILED (workers not responding)"
        failures=$((failures + 1))
    fi

    # 5. SSL
    if [ "$DOMAIN" != "localhost" ] && [ "$DOMAIN" != "" ]; then
        log "Checking SSL for $DOMAIN ..."
        SSL_CHECK=$(curl -s -o /dev/null -w "%{http_code}" "https://$DOMAIN/" 2>/dev/null || echo "000")
        if [ "$SSL_CHECK" = "200" ] || [ "$SSL_CHECK" = "301" ] || [ "$SSL_CHECK" = "302" ]; then
            log "SSL: PASSED (HTTPS $SSL_CHECK)"
        else
            warn "SSL: FAILED (HTTPS $SSL_CHECK — may need to run init-ssl.sh)"
            failures=$((failures + 1))
        fi
    fi

    # 6. Prometheus targets
    log "Checking Prometheus targets ..."
    PROM_TARGETS=$(curl -sf http://localhost:9090/api/v1/targets 2>/dev/null | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    targets = data.get('data', {}).get('activeTargets', [])
    up = sum(1 for t in targets if t.get('health') == 'up')
    total = len(targets)
    print(f'{up}/{total} targets up')
except:
    print('unable to parse')
" 2>/dev/null || echo "unreachable")
    log "Prometheus: $PROM_TARGETS"

    # Summary
    echo ""
    DURATION=$(( $(date +%s) - START_TIME ))
    if [ "$failures" -eq 0 ]; then
        echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
        echo -e "${GREEN}  DEPLOYMENT SUCCESSFUL — ${DURATION}s${NC}"
        echo -e "${GREEN}  All checks passed${NC}"
        echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
    else
        echo -e "${YELLOW}════════════════════════════════════════════════════════════${NC}"
        echo -e "${YELLOW}  DEPLOYMENT COMPLETE — ${failures} check(s) failed${NC}"
        echo -e "${YELLOW}  Review warnings above${NC}"
        echo -e "${YELLOW}════════════════════════════════════════════════════════════${NC}"
        exit 1
    fi
}

# =============================================================================
# Main
# =============================================================================

echo -e "${BLUE}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║          Creator OS — Production Deployment                 ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════════════╝${NC}"

preflight "$@"
validate_git "$@"
validate_config

if [ "$DRY_RUN" = "1" ]; then
    echo ""
    echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}  DRY RUN COMPLETE — all validations passed${NC}"
    echo -e "${GREEN}  Set DRY_RUN=0 or omit to deploy${NC}"
    echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
    exit 0
fi

build_images
security_scan
run_migration
deploy_stack
verify_deployment
