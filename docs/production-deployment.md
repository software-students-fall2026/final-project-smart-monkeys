# Monkey Mayhem — Production Deployment

## Production Environment

The application is deployed on a DigitalOcean Droplet with:

- Ubuntu 24.04 LTS
- 1 vCPU
- 2 GB RAM
- 50 GB SSD storage
- Docker Engine
- Docker Compose
- Nginx
- Certbot

Live application: https://162.243.238.182

## Server Configuration

Docker Engine and Docker Compose are installed using Docker's official
Ubuntu package repository.

The server firewall permits incoming connections on:

- Port 22 — SSH
- Port 80 — HTTP and certificate verification
- Port 443 — HTTPS

MongoDB and the game engine are not exposed directly to the internet.

## Deployment Directory

The production configuration is located in `/opt/monkey-mayhem`.

The directory contains:

- `compose.yaml`
- `.env`
- `mongodb/init.js`

Production configuration files are owned by root. The `.env` file
has permission mode `600`.

The Docker Compose project name is `monkey-mayhem`.

## Environment Variables

Use the repository's root `.env.example` file as the configuration
template.

The production environment requires:

| Variable | Purpose |
| --- | --- |
| APP_ENV | Set to production |
| GAME_ENGINE_URL | Internal game engine service URL |
| SECRET_KEY | Flask session signing key |
| MONGO_INITDB_ROOT_USERNAME | MongoDB administrator username |
| MONGO_INITDB_ROOT_PASSWORD | MongoDB administrator password |
| MONGO_DB_NAME | Application database name |
| MONGO_USERNAME | Application database username |
| MONGO_PASSWORD | Application database password |
| WEB_APP_IMAGE | Web application Docker Hub image |
| GAME_ENGINE_IMAGE | Game engine Docker Hub image |

Generate independent, secure random values for passwords and the
Flask secret key. Never commit production credentials to Git.

The internal game engine URL is `http://game-engine:5001`.

Both custom Docker images should use the same Git commit SHA.

## Starting the Application

From the production server:

```bash
cd /opt/monkey-mayhem

sudo docker compose -p monkey-mayhem config --quiet
sudo docker compose -p monkey-mayhem pull
sudo docker compose -p monkey-mayhem up -d --no-build --wait
```

## Checking Container Status

```bash
sudo docker compose -p monkey-mayhem ps
```

All three services should report a healthy status.

## Checking Application Health

```bash
curl -fsS https://162.243.238.182/health
curl -fsS https://162.243.238.182/ready
```

Both endpoints should return:

```json
{"status":"ok"}
```

## HTTPS Configuration

Nginx listens on ports 80 and 443 and forwards HTTPS requests to the
web application at `http://127.0.0.1:8080`.

HTTP requests are redirected to HTTPS, except for ACME certificate
verification requests.

The HTTPS certificate is issued by Let's Encrypt using Certbot's
short-lived IP address certificate profile.

Certbot is configured to renew the certificate automatically and
reload Nginx after successful renewal.

Check certificate status:

```bash
sudo /snap/bin/certbot certificates
```

Test certificate renewal:

```bash
sudo /snap/bin/certbot renew --dry-run
```

Check the renewal timer:

```bash
sudo systemctl list-timers --all | grep certbot
```

## Deployment Authentication

A dedicated SSH key is used for automated deployment.

The key is restricted to executing the server-side deployment script:

`/usr/local/sbin/monkey-mayhem-deploy`

The script accepts a Git commit SHA, pulls matching images for both
custom subsystems, updates the running containers, and verifies
application health.

Deployments are serialized using a file lock.

If container startup or application health verification fails, the
script attempts to restore the previously configured image versions.

GitHub Actions uses the following repository configuration:

| Name | Type |
| --- | --- |
| DOCKERHUB_USERNAME | Repository variable |
| DOCKERHUB_TOKEN | Repository secret |
| DO_DEPLOY_HOST | Repository variable |
| DO_DEPLOY_USER | Repository variable |
| DO_DEPLOY_SSH_KEY | Repository secret |
| DO_KNOWN_HOSTS | Repository secret |

The SSH host key is verified during deployment.

Actual credentials and private keys are not included in the repository.

Changes to the production Compose configuration, database initialization
script, or Nginx configuration require a separate server configuration
update. Application image deployment does not automatically replace
these infrastructure files.

## Automated Deployment Workflow

Successful pushes to `main` trigger the separate web application
and game engine CI/CD workflows.

After testing and publishing their Docker images, both workflows
invoke the shared deployment workflow located at
`.github/workflows/deploy.yml`.

The workflow waits for matching commit-specific images, checks
whether the commit is current, and connects to the production
server using restricted SSH authentication.

The server-side deployment script updates the containers and
checks application health before saving the new image versions.

Production deployment is restricted to pushes to `main`.
Pull request workflows do not modify the production environment.

The automated deployment pipeline has been successfully verified
on the DigitalOcean production server.

## Database Persistence

MongoDB stores its data in the named Docker volume
`monkey-mayhem_mongodb_data`.

The database initialization script runs automatically when MongoDB
starts with an empty database volume.

Normal application updates preserve the existing database volume.

Do not use `docker compose down -v` in production because it removes
persistent application data.

## Monitoring and Troubleshooting

View application logs:

```bash
sudo docker compose -p monkey-mayhem logs --tail=100 web-app
```

View game engine logs:

```bash
sudo docker compose -p monkey-mayhem logs --tail=100 game-engine
```

View MongoDB logs:

```bash
sudo docker compose -p monkey-mayhem logs --tail=100 mongodb
```

Check resource consumption:

```bash
sudo docker stats --no-stream
free -h
df -h /
```

Validate Nginx configuration:

```bash
sudo nginx -t
```

## Server Restart Recovery

Docker and Nginx are enabled to start automatically when Ubuntu boots.

All three containers use the `unless-stopped` restart policy.

Server restart recovery was manually verified, including successful
HTTPS access, healthy containers, and preservation of saved user
progress.