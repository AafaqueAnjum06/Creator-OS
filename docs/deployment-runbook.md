# Deployment Runbook

## Prerequisites

- Linux server (Ubuntu 24.04 recommended) with:
  - Docker + Docker Compose installed
  - Git installed
  - Ports 80 and 443 open
- Domain name pointing to server IP (A record)
- Google OAuth credentials (update redirect URIs after deployment)
- PostHog project created (free tier: app.posthog.com)

---

## Step 1 — Server Setup

```bash
# SSH into your server
ssh root@your-server-ip

# Install Docker
curl -fsSL https://get.docker.com | sh
systemctl enable --now docker

# Install Docker Compose
curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Clone the repository
git clone https://github.com/AafaqueAnjum06/creator-analytics-assistant-v2.git /opt/creator-os
cd /opt/creator-os
```

---

## Step 2 — Configure Environment

```bash
# Copy production env file
cp .env.production.example .env.production

# Edit with your values
nano .env.production
```

### Required changes in `.env.production`:

| Variable | Value | Source |
|----------|-------|--------|
| `DOMAIN` | `yourdomain.com` | Your domain |
| `FRONTEND_URL` | `https://yourdomain.com` | Your domain |
| `BACKEND_URL` | `https://api.yourdomain.com` | Your domain |
| `NEXT_PUBLIC_API_URL` | `https://api.yourdomain.com/api/v1` | Your domain |
| `GOOGLE_CLIENT_ID` | Existing value | Google Cloud Console |
| `GOOGLE_CLIENT_SECRET` | Existing value | Google Cloud Console |
| `NEXT_PUBLIC_POSTHOG_KEY` | `phc_xxx` | PostHog project settings |
| `SENTRY_DSN` | `https://xxx@xxx.ingest.sentry.io/xxx` | Sentry project settings |
| `FLOWER_PASSWORD` | Generate a random password | `openssl rand -hex 16` |

### Google OAuth — Update Redirect URIs

In Google Cloud Console → APIs & Services → Credentials → Edit OAuth 2.0 Client ID:

**Authorized redirect URIs:**
```
https://api.yourdomain.com/api/v1/auth/callback
http://localhost:8000/api/v1/auth/callback  (for local dev)
```

---

## Step 3 — SSL Certificates

```bash
# Start nginx with port 80 (for ACME challenge)
docker compose -f docker-compose.prod.yml up -d nginx

# Provision SSL certificates
DOMAIN=yourdomain.com CERTBOT_EMAIL=admin@yourdomain.com ./scripts/init-ssl.sh

# Verify certificates were created
ls -la /etc/letsencrypt/live/yourdomain.com/
```

---

## Step 4 — Deploy

```bash
# Build and start all services
docker compose -f docker-compose.prod.yml up -d --build

# Check all services are healthy
docker compose -f docker-compose.prod.yml ps

# Apply database migrations
docker compose -f docker-compose.prod.yml exec backend alembic upgrade head

# Verify health endpoint
curl -f https://yourdomain.com/api/v1/health

# Verify frontend loads
curl -f https://yourdomain.com/
```

---

## Step 5 — Verify

### Health Check
```bash
curl https://yourdomain.com/api/v1/health
# Expected: {"status":"healthy","database":"ok","redis":"ok","celery":"ok",...}
```

### Landing Page
```bash
curl -I https://yourdomain.com/
# Expected: 200 OK with HTML content
```

### Google OAuth
```bash
# Open in browser: https://yourdomain.com/
# Click "Sign in with Google"
# Complete OAuth flow
# Should redirect to /onboarding
```

---

## Step 6 — Post-Deployment Verification

```bash
# Check logs for errors
docker compose -f docker-compose.prod.yml logs backend --tail 50
docker compose -f docker-compose.prod.yml logs frontend --tail 50

# Verify Celery workers
docker compose -f docker-compose.prod.yml exec celery-worker celery -A app.tasks.celery_app inspect ping

# Check Prometheus targets
curl http://localhost:9090/targets

# Access Grafana
# Open: https://yourdomain.com (port 3001 on server via tunnel)
# Default: admin / admin

# Monitor Sentry for errors
# Check your Sentry project dashboard

# Verify PostHog events
# Check your PostHog project → Events → "Live events"
```

---

## Step 7 — Backup Verification

```bash
# Check backup logs
docker compose -f docker-compose.prod.yml logs postgres-backup --tail 20

# List backup files
docker compose -f docker-compose.prod.yml exec postgres-backup ls -la /backups/latest/
```

---

## Rollback

```bash
# Rollback to previous Docker images
docker compose -f docker-compose.prod.yml up -d --rollback backend
docker compose -f docker-compose.prod.yml up -d --rollback frontend

# Rollback database migration
docker compose -f docker-compose.prod.yml exec backend alembic downgrade -1
```

---

## Maintenance

### Update
```bash
cd /opt/creator-os
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

### View Logs
```bash
docker compose -f docker-compose.prod.yml logs -f backend   # API logs
docker compose -f docker-compose.prod.yml logs -f frontend  # Frontend logs
docker compose -f docker-compose.prod.yml logs -f celery-worker  # Worker logs
```

### Restart Service
```bash
docker compose -f docker-compose.prod.yml restart backend
```

### Full Rebuild
```bash
docker compose -f docker-compose.prod.yml down
docker compose -f docker-compose.prod.yml up -d --build
```
