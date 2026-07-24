# Operational Runbook

## Service Health

```bash
# Check all services status
docker compose -f docker-compose.prod.yml ps

# View logs
docker compose -f docker-compose.prod.yml logs -f --tail=100 backend
docker compose -f docker-compose.prod.yml logs -f --tail=100 celery-worker

# Check health endpoints
curl -f http://localhost:8000/api/v1/health
curl -f http://localhost:9090/-/healthy   # Prometheus
```

## SSL Certificates

```bash
# Initial provisioning
DOMAIN=your-domain.com CERTBOT_EMAIL=admin@your-domain.com ./scripts/init-ssl.sh

# Manual renewal
./scripts/renew-ssl.sh

# Check cert expiry
docker compose -f docker-compose.prod.yml exec nginx openssl x509 -in /etc/letsencrypt/live/${DOMAIN}/fullchain.pem -noout -dates
```

## Database Backups

```bash
# Manual backup
docker compose -f docker-compose.prod.yml exec postgres-backup backup

# List backups
docker compose -f docker-compose.prod.yml exec postgres-backup ls -la /backups/latest/

# Restore from latest
./scripts/restore-from-backup.sh

# Restore specific file
./scripts/restore-from-backup.sh backup_20240101_000000.sql.gz
```

## Monitoring

- **Grafana**: http://localhost:3001 (admin / ${GRAFANA_PASSWORD})
- **Prometheus**: http://localhost:9090
- **Flower (Celery)**: https://your-domain.com/flower/ (admin / ${FLOWER_PASSWORD})

## Secret Rotation

```bash
./scripts/rotate-secrets.sh   # Shows step-by-step per-provider
./scripts/check-secrets.sh    # Verify no secrets in tracked files
```

## Common Issues

### nginx fails to start
```bash
docker compose -f docker-compose.prod.yml logs nginx
# Entrypoint generates self-signed fallback certs automatically
```

### Certbot validation fails
- Ensure port 80 is reachable from the internet
- Verify DNS resolves to the server IP
- Check nginx is running: `docker compose -f docker-compose.prod.yml ps nginx`

### Backend won't start
- Check database connectivity: `docker compose -f docker-compose.prod.yml exec backend python -c "from app.core.database import engine; engine.connect()"`
- Run migrations: `docker compose -f docker-compose.prod.yml exec backend alembic upgrade head`

### Disk space
```bash
# Prune unused Docker resources
docker system prune -af --volumes

# Check backup disk usage
docker compose -f docker-compose.prod.yml exec postgres-backup du -sh /backups
```

## Rollback

```bash
# Revert to previous Docker image
docker compose -f docker-compose.prod.yml pull backend
docker compose -f docker-compose.prod.yml up -d backend

# Restore database from backup
./scripts/restore-from-backup.sh
```
