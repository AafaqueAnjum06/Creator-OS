# Production Deployment Checklist

## Pre-Deployment

### Environment Configuration
- [ ] `.env.production` created from `.env.production.example`
- [ ] `JWT_SECRET_KEY` set to strong random value (32+ hex chars)
- [ ] `SESSION_SECRET_KEY` set to unique random value
- [ ] `DATABASE_URL` points to production PostgreSQL with SSL
- [ ] `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` configured
- [ ] `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` set to production OAuth credentials
- [ ] OAuth redirect URIs updated in Google Cloud Console
- [ ] `FRONTEND_URL` and `BACKEND_URL` set to production domains
- [ ] `NEXT_PUBLIC_API_URL` set to production API domain
- [ ] `SECURE_COOKIES=true`
- [ ] `LOG_FORMAT=json`
- [ ] `SENTRY_DSN` configured with production DSN
- [ ] LLM provider API keys set (Gemini, NVIDIA, Grok)

### Database
- [ ] PostgreSQL 16 running with SSL enabled
- [ ] Strong `POSTGRES_PASSWORD` set
- [ ] Connection pooling configured (recommended: PgBouncer or built-in pool)
- [ ] Migrations applied: `alembic upgrade head`
- [ ] Indexes verified
- [ ] Backup strategy tested

### SSL/TLS
- [ ] SSL certificates obtained (Let's Encrypt / paid CA)
- [ ] Certificates placed in `nginx/ssl/` directory
- [ ] Auto-renewal configured for Let's Encrypt
- [ ] nginx SSL configuration verified: `nginx -t`

## Deployment

### Docker
- [ ] `docker compose -f docker-compose.prod.yml build` succeeds
- [ ] `docker compose -f docker-compose.prod.yml config` validates
- [ ] All services start: `docker compose -f docker-compose.prod.yml up -d`
- [ ] Health checks pass for all services
- [ ] Resource limits applied as configured

### Verification
- [ ] Health endpoint responds: `curl https://your-domain.com/api/v1/health`
- [ ] Frontend loads: `curl https://your-domain.com`
- [ ] API responds: `curl https://your-domain.com/api/v1/`
- [ ] SSL works: `curl -I https://your-domain.com`
- [ ] Security headers present
- [ ] CORS configured correctly
- [ ] Rate limiting active

## Post-Deployment

### Monitoring
- [ ] Sentry capturing errors (inject a test error)
- [ ] Metrics dashboard accessible: `GET /api/v1/metrics/dashboard`
- [ ] Flower monitoring accessible (with auth): `/flower/`
- [ ] Logs streaming to centralized logging (if configured)
- [ ] Uptime monitoring set up (e.g., UptimeRobot, Pingdom)

### Backup
- [ ] Automated daily backups configured (cron job or container)
- [ ] Backup retention policy enforced (30 days)
- [ ] Restore procedure documented and tested
- [ ] Backups stored off-server (S3/GCS/separate volume)

### Security
- [ ] All endpoints require authentication where expected
- [ ] Rate limiting active on API and login endpoints
- [ ] Security headers verified with securityheaders.com
- [ ] CORS restricted to `FRONTEND_URL` only
- [ ] No secrets exposed in client-side code
- [ ] Token blacklist working for logout
- [ ] User data isolation verified

### Performance
- [ ] Load testing completed (see loadtests/locustfile.py)
- [ ] Database query performance acceptable
- [ ] API response times within SLA
- [ ] Memory usage within container limits
- [ ] CPU usage below 80% under expected load

## Emergency Procedures

### Database Restore
```bash
# List available backups
python scripts/restore_db.py --list

# Restore latest backup
python scripts/restore_db.py --latest

# Restore specific backup
python scripts/restore_db.py backup_20260623_120000.sql
```

### Service Restart
```bash
# Restart all services
docker compose -f docker-compose.prod.yml restart

# Restart single service
docker compose -f docker-compose.prod.yml restart backend

# View logs
docker compose -f docker-compose.prod.yml logs -f backend
```

### Rollback
```bash
# Rollback database migration
alembic downgrade -1

# Rollback to previous Docker image
docker compose -f docker-compose.prod.yml up -d --rollback backend
```

## Incident Response

1. Check Sentry for error details
2. Check service logs: `docker compose logs -f <service>`
3. Check health endpoints
4. Verify database connectivity
5. Check Redis/Celery connectivity
6. Verify resource usage (memory, CPU, disk)
7. Restart affected service if needed
8. Escalate if unable to resolve within SLA

## Capacity Planning

| Metric | Warning | Critical | Action |
|--------|---------|----------|--------|
| CPU Usage | >70% | >90% | Scale horizontally |
| Memory Usage | >80% | >95% | Increase limits |
| Disk Usage | >75% | >90% | Clean up / expand |
| API Response Time (p95) | >500ms | >2s | Optimize queries |
| Error Rate | >1% | >5% | Investigate |
| Active Users | >80% of capacity | >95% | Scale infrastructure |
