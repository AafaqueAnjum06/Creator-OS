# Beta Launch Checklist

## Pre-Launch

### DNS & SSL
- [ ] Domain DNS A/AAAA records point to server IP
- [ ] `DOMAIN` set in `.env.production`
- [ ] Let's Encrypt certificates provisioned (run `./scripts/init-ssl.sh`)
- [ ] HTTPS verified: `curl -I https://your-domain.com`

### Secrets
- [ ] All secrets rotated at provider dashboards (see `./scripts/rotate-secrets.sh`)
- [ ] `.env.production` updated with new credentials
- [ ] Test that all providers work: `python -c "from app.services.ai_engine.llm.factory import LLMFactory; LLMFactory.get_provider()"`

### Infrastructure
- [ ] Docker Compose config valid: `docker compose -f docker-compose.prod.yml config`
- [ ] All services healthy: `docker compose -f docker-compose.prod.yml ps`
- [ ] Database migrations applied: `docker compose -f docker-compose.prod.yml exec backend alembic upgrade head`
- [ ] Celery workers connected: `docker compose -f docker-compose.prod.yml exec celery-worker celery -A app.tasks.celery_app inspect ping`
- [ ] Prometheus scraping: check http://localhost:9090/targets
- [ ] Grafana accessible: http://localhost:3001
- [ ] Flower accessible: https://your-domain.com/flower/

### Testing
- [ ] Smoke test passes: `k6 run loadtests/smoke.js`
- [ ] Health endpoint returns 200: `curl -f https://your-domain.com/api/v1/health`
- [ ] Demo user can log in via Google OAuth
- [ ] Dashboard loads with data
- [ ] Creator Brain generates insights
- [ ] Video sync works for a test channel

### Monitoring & Alerts
- [ ] Prometheus alert rules configured
- [ ] Email/Slack notification for alerts configured in Grafana
- [ ] Backup ran successfully (check `/backups/latest/`)
- [ ] Log rotation configured (Docker json-file defaults: 10m per file, 3 files)

### Security
- [ ] TLS 1.2/1.3 only (no SSLv3, TLS 1.0/1.1)
- [ ] HSTS header present: `curl -sI https://your-domain.com | grep -i strict-transport`
- [ ] Rate limiting active: `curl -sI https://your-domain.com/api/v1/health`
- [ ] `.env.production` not tracked in git: `git ls-files .env.production`

## Launch
- [ ] Turn off maintenance mode
- [ ] Monitor error rates for 30 minutes
- [ ] Verify no Sentry errors spike
- [ ] Confirm backup ran on schedule
- [ ] Announce to beta testers

## Post-Launch (Week 1)
- [ ] Review Prometheus metrics daily
- [ ] Check disk usage: `df -h`
- [ ] Verify cert renewal (every 12h by certbot-renew)
- [ ] Monitor Celery queue depth
- [ ] Collect beta tester feedback
- [ ] Tune rate limits based on real traffic patterns
