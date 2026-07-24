# SSL Certificate Setup

SSL is now fully automated via Let's Encrypt + Certbot integrated into
`docker-compose.prod.yml`. Manual steps are only required once per domain.

## Architecture

- `certbot` service in docker-compose handles renewal every 12 hours
- `nginx` entrypoint (`entrypoint.sh`) generates self-signed fallback certs
  on first boot, allowing the stack to start before Let's Encrypt runs
- Shared volumes `certbot-www` (for ACME HTTP challenges) and `certbot-conf`
  (certificate storage) connect nginx and certbot
- `nginx.conf.template` uses `${DOMAIN}` for cert paths and server_name,
  expanded by `envsubst` at container start

## First-time Setup (one-time per domain)

1. Ensure DNS records point to your server IP.

2. Set `DOMAIN=your-domain.com` in `.env.production`.

3. Start nginx (starts with self-signed fallback, serves ACME challenges):
   ```bash
   docker compose -f docker-compose.prod.yml up -d nginx
   ```

4. Provision real Let's Encrypt certificates:
   ```bash
   DOMAIN=your-domain.com CERTBOT_EMAIL=admin@your-domain.com ./scripts/init-ssl.sh
   ```

5. Verify HTTPS is working with trusted certificates.

## Auto-renewal

The certbot service runs `certbot renew` every 12 hours. Renewed certificates
become live on the next nginx reload (or you can reload manually).

## Manual Renewal

```bash
./scripts/renew-ssl.sh
```

## Troubleshooting

- **nginx fails to start**: Check `docker compose logs nginx`. The entrypoint
  generates self-signed certs if Let's Encrypt certs don't exist yet.
- **Certbot fails to validate domain**: Ensure port 80 is reachable from the
  internet and DNS resolves to this server.
- **Certificate not picked up**: Run `docker compose exec nginx nginx -s reload`
  after provisioning.
