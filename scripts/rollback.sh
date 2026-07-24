#!/bin/bash
set -euo pipefail

# =============================================================================
# Creator OS — Rollback Script
#
# Rolls back the production deployment to a previous version.
# Supports: container rollback, database migration rollback, image revert.
#
# Usage:
#   ./scripts/rollback.sh                    # rollback containers only
#   ./scripts/rollback.sh --db               # rollback containers + DB migration
#   ./scripts/rollback.sh --db-only          # rollback DB migration only
#   ./scripts/rollback.sh --image <tag>      # rollback to specific image tag
#   DRY_RUN=1 ./scripts/rollback.sh          # show what would happen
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

cd "$PROJECT_DIR"

# Docker Compose command
if docker compose version >/dev/null 2>&1; then
    COMPOSE="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
    COMPOSE="docker-compose"
else
    echo "ERROR: Docker Compose not found"
    exit 1
fi

COMPOSE_FILE="docker-compose.prod.yml"

confirm() {
    if [ "$DRY_RUN" = "1" ]; then
        return 0
    fi
    echo -e "${YELLOW}WARNING: $1${NC}"
    read -rp "Type 'yes' to continue: " REPLY
    if [ "$REPLY" != "yes" ]; then
        echo "Rollback aborted."
        exit 1
    fi
}

log()  { echo -e "${GREEN}[$(date +%H:%M:%S)]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*" >&2; }
fail() { echo -e "${RED}[FAIL]${NC} $*" >&2; exit 1; }

# =============================================================================
# Rollback containers using Docker Compose --rollback
# =============================================================================
rollback_containers() {
    local target_tag="${1:-}"

    log "Rolling back containers..."

    if [ -n "$target_tag" ]; then
        confirm "This will tag and redeploy images with tag '$target_tag'."
        log "Using image tag: $target_tag"
        if [ "$DRY_RUN" != "1" ]; then
            export IMAGE_TAG="$target_tag"
            $COMPOSE -f "$COMPOSE_FILE" up -d --remove-orphans
        fi
    else
        confirm "This will roll back backend and frontend to previous container versions."
        if [ "$DRY_RUN" != "1" ]; then
            $COMPOSE -f "$COMPOSE_FILE" up -d --rollback backend || warn "Backend rollback failed"
            $COMPOSE -f "$COMPOSE_FILE" up -d --rollback frontend || warn "Frontend rollback failed"
            $COMPOSE -f "$COMPOSE_FILE" up -d --rollback celery-worker || warn "Celery worker rollback failed"
        fi
    fi

    log "Waiting for services to stabilize..."
    sleep 15

    # Verify health
    local ok=true
    for svc in backend frontend; do
        local status
        status=$($COMPOSE -f "$COMPOSE_FILE" ps --format '{{.Status}}' "$svc" 2>/dev/null || echo "unknown")
        if [[ "$status" == *"healthy"* ]] || [[ "$status" == *"up"* ]]; then
            log "  $svc: $status"
        else
            warn "  $svc: $status (may be unhealthy)"
            ok=false
        fi
    done

    if [ "$ok" = true ]; then
        log "Container rollback: SUCCESS"
    else
        warn "Container rollback: some services may be unhealthy"
    fi
}

# =============================================================================
# Rollback database migration
# =============================================================================
rollback_database() {
    local steps="${1:-1}"

    confirm "This will downgrade the database by $steps revision(s). Data may be lost."

    log "Rolling back database by $steps revision(s)..."

    if [ "$DRY_RUN" != "1" ]; then
        # Ensure postgres is running
        $COMPOSE -f "$COMPOSE_FILE" up -d postgres redis

        # Run downgrade
        if [ "$steps" = "all" ]; then
            $COMPOSE -f "$COMPOSE_FILE" run --rm --no-deps backend alembic downgrade base
            log "Database rolled back to base (all migrations reverted)"
        else
            for ((i = 0; i < steps; i++)); do
                $COMPOSE -f "$COMPOSE_FILE" run --rm --no-deps backend alembic downgrade -1
            done
            log "Database rolled back by $steps revision(s)"
        fi

        # Verify
        $COMPOSE -f "$COMPOSE_FILE" run --rm --no-deps backend alembic current
    fi

    log "Database rollback: SUCCESS"
}

# =============================================================================
# Full rollback (containers + database)
# =============================================================================
rollback_full() {
    local target_tag="${1:-}"

    log "Performing full rollback..."

    rollback_database 1
    rollback_containers "$target_tag"

    # Final verification
    log "Running post-rollback health check..."
    if [ "$DRY_RUN" != "1" ]; then
        sleep 10
        HEALTH=$(curl -sf http://localhost:8000/api/v1/health 2>/dev/null || echo "unreachable")
        if [ "$HEALTH" != "unreachable" ]; then
            log "Post-rollback health: OK"
        else
            warn "Post-rollback health: FAILED — endpoint unreachable"
        fi

        FRONTEND=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/ 2>/dev/null || echo "000")
        if [ "$FRONTEND" = "200" ] || [ "$FRONTEND" = "301" ] || [ "$FRONTEND" = "302" ]; then
            log "Post-rollback frontend: OK (HTTP $FRONTEND)"
        else
            warn "Post-rollback frontend: FAILED (HTTP $FRONTEND)"
        fi
    fi

    log "Full rollback: COMPLETE"
}

# =============================================================================
# Show recent versions
# =============================================================================
show_history() {
    echo ""
    echo "=== Recent Git Tags ==="
    git tag --sort=-version:refname | head -5

    echo ""
    echo "=== Current Images ==="
    $COMPOSE -f "$COMPOSE_FILE" images 2>/dev/null || true

    echo ""
    echo "=== Current Containers ==="
    $COMPOSE -f "$COMPOSE_FILE" ps --format 'table {{.Name}}\t{{.Image}}\t{{.Status}}' 2>/dev/null || true

    echo ""
    echo "=== Alembic Current Revision ==="
    $COMPOSE -f "$COMPOSE_FILE" run --rm --no-deps backend alembic current 2>/dev/null || true

    echo ""
    echo "=== Alembic History (last 5) ==="
    $COMPOSE -f "$COMPOSE_FILE" run --rm --no-deps backend alembic history 2>/dev/null | tail -5 || true
}

# =============================================================================
# Main
# =============================================================================

echo -e "${RED}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${RED}║          Creator OS — Production Rollback                    ║${NC}"
echo -e "${RED}╚══════════════════════════════════════════════════════════════╝${NC}"

# Parse arguments
MODE="containers"
DB_STEPS=1
IMAGE_TAG=""

while [ $# -gt 0 ]; do
    case "$1" in
        --db)
            MODE="full"
            DB_STEPS=1
            shift
            ;;
        --db-only)
            MODE="db-only"
            DB_STEPS="${2:-1}"
            shift 2
            ;;
        --image)
            MODE="image"
            IMAGE_TAG="$2"
            shift 2
            ;;
        --history|--status)
            MODE="history"
            shift
            ;;
        --help|-h)
            echo "Usage: $0 [--db|--db-only N|--image TAG|--history]"
            echo ""
            echo "  (no args)     Rollback containers only"
            echo "  --db          Rollback containers + database (1 revision)"
            echo "  --db-only N   Rollback database only (N revisions, default 1)"
            echo "  --image TAG   Rollback to specific image tag"
            echo "  --history     Show current state and recent versions"
            echo "  --help        Show this help"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

case "$MODE" in
    containers)
        rollback_containers
        ;;
    full)
        rollback_full
        ;;
    db-only)
        rollback_database "$DB_STEPS"
        ;;
    image)
        rollback_containers "$IMAGE_TAG"
        ;;
    history)
        show_history
        ;;
esac
