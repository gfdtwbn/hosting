# Production Deployment Guide (Linux VPS)

## 1. Provision Server & Install Docker
Install Docker Engine and Docker Compose plugin on Ubuntu 22.04/24.04. Shared hosting without container support is not suitable.

## 2. Configure Environment
```bash
sudo mkdir -p /opt/autohost && cd /opt/autohost
cp .env.example .env
```
Set strong 32+ character random values for `AUTOHOST_SECRET_KEY`, `AUTOHOST_ENCRYPTION_KEY`, and `POSTGRES_PASSWORD`. Change `AUTOHOST_ADMIN_PASSWORD` immediately.

## 3. Configure Wildcard DNS & TLS (HTTPS)
1. Point `yourdomain.com` and `*.yourdomain.com` A records to your VPS public IP.
2. Obtain wildcard TLS certificates via Certbot (`certbot certonly --manual --preferred-challenges dns -d yourdomain.com -d '*.yourdomain.com'`) or terminate TLS in Traefik/Caddy/Nginx.
3. Update `AUTOHOST_DOMAIN=yourdomain.com` and `AUTOHOST_PUBLIC_SCHEME=https` in `.env`.

## 4. Enable Automatic Reboot Persistence with systemd
```bash
sudo cp infra/systemd/autohost.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now autohost.service
```
On VPS reboot, systemd starts Docker, PostgreSQL, Redis, FastAPI, Recovery Worker, Frontend, and Nginx. The Project Recovery Manager reads persisted project state from PostgreSQL and restarts eligible applications automatically.
