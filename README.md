# Monkey Mayhem

[![Web App CI/CD](https://github.com/software-students-fall2026/final-project-smart-monkeys/actions/workflows/web-app.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/final-project-smart-monkeys/actions/workflows/web-app.yml)
[![Game Engine CI/CD](https://github.com/software-students-fall2026/final-project-smart-monkeys/actions/workflows/game-engine.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/final-project-smart-monkeys/actions/workflows/game-engine.yml)

**Live Application:** [Play Monkey Mayhem](https://162.243.238.182)

A voice-controlled jungle platformer where your voice
controls the adventure.

## About the Project

Monkey Mayhem is a browser-based platformer in which
players control a monkey navigating procedurally
generated jungle levels.

Players can use their microphone to move and jump,
collect bananas, avoid obstacles and reach the end
of each level. Keyboard controls are also available.

Registered players can earn XP, track their progress,
view their game history and compete on a leaderboard.

The project was developed by Smart Monkeys for
NYU's Software Engineering course in Fall 2026.

## Features

- Voice-controlled movement and jumping.
- Alternative keyboard controls.
- Adjustable microphone sensitivity.
- Procedurally generated jungle levels.
- Banana collection and obstacle avoidance.
- Start, pause, resume and restart functionality.
- Player registration and authentication.
- Persistent XP, preferences and game history.
- Global leaderboard.
- Guest gameplay.
- Responsive website and gameplay interface.

Microphone audio is processed locally in the player's
browser. Raw audio is not recorded, stored or transmitted
to the server.

## Screenshots

### Gameplay

![Monkey Mayhem gameplay](docs/screenshots/gameplay.png)

### Homepage

![Monkey Mayhem homepage](docs/screenshots/homepage.png)

### Player Dashboard

![Monkey Mayhem player dashboard](docs/screenshots/dashboard.png)

## Team

- [Rayyan Ahmed](https://github.com/RayyanAhmed21)
- [Biniam](https://github.com/BTSM10)
- [Rwan](https://github.com/rz3007)
- [Bereket](https://github.com/Bereket-454)
- [Abel](https://github.com/Abel200595)

## System Architecture

Monkey Mayhem consists of three subsystems.

| Subsystem | Technology | Responsibility |
|---|---|---|
| Web Application | Python, Flask, JavaScript, Phaser | Website, browser gameplay, authentication, preferences and results |
| Game Engine | Python, Flask | Procedural level generation and level validation |
| Database | MongoDB | Player accounts, preferences, progress and game history |

The browser communicates with the Flask web application.
The web application communicates with the game engine
and MongoDB through an internal Docker network.

The game engine and database are not directly exposed
to the public internet.

## Docker Hub Images

| Subsystem | Container Image |
|---|---|
| Web Application | [monkey-mayhem-web-app](https://hub.docker.com/r/bereketdemeke/monkey-mayhem-web-app) |
| Game Engine | [monkey-mayhem-game-engine](https://hub.docker.com/r/bereketdemeke/monkey-mayhem-game-engine) |
| MongoDB | [Official MongoDB Image](https://hub.docker.com/_/mongo) |

## Getting Started

### Prerequisites

- Git
- Docker Desktop or Docker Engine
- Docker Compose v2 or later
- A modern web browser
- A microphone (optional for keyboard-controlled gameplay)

Verify that Docker is installed and running:

```bash
docker --version
docker compose version
docker ps
```

### 1. Clone the repository

```bash
git clone https://github.com/software-students-fall2026/final-project-smart-monkeys.git
cd final-project-smart-monkeys
```

### 2. Configure the environment

Create a `.env` file using the provided `.env.example`.

On macOS, Linux or Git Bash:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

If a `.env` file already exists, do not overwrite it.

Configure the following variables:

| Variable | Description |
|---|---|
| APP_ENV | Application environment; use development locally |
| SECRET_KEY | Secret used to sign Flask sessions |
| GAME_ENGINE_URL | Internal game engine service address |
| MONGO_INITDB_ROOT_USERNAME | MongoDB administrator username |
| MONGO_INITDB_ROOT_PASSWORD | MongoDB administrator password |
| MONGO_DB_NAME | Application database name |
| MONGO_USERNAME | Application database username |
| MONGO_PASSWORD | Application database password |

For local development, an example configuration is:

```dotenv
APP_ENV=development
GAME_ENGINE_URL=http://game-engine:5001
SECRET_KEY=replace-with-random-secret

MONGO_INITDB_ROOT_USERNAME=admin
MONGO_INITDB_ROOT_PASSWORD=replace-with-admin-password

MONGO_DB_NAME=monkey_mayhem
MONGO_USERNAME=monkey_app
MONGO_PASSWORD=replace-with-app-password
```

Replace the placeholder passwords and secret key with
independently generated secure values before starting.

If Python is installed, a random value can be generated with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Use `python3` instead of `python` if required by your
operating system.

If Python is not installed on the host machine, Docker can
also generate a secure random value:

```bash
docker run --rm python:3.12-slim-bookworm python -c "import secrets; print(secrets.token_hex(32))"
```

Run the command separately for each required secret.

When using Docker Compose, only the root `.env` file is
required. The `web-app/.env.example` template is provided
for standalone web application development.

MongoDB credentials are initialized when the database volume
is first created. Changing the environment variables alone
does not change credentials in an existing database.

Never commit real credentials or `.env` files.

### 3. Start the application

From the repository root:

```bash
docker compose config --quiet
docker compose up --build -d --wait
docker compose ps
```

All three services should report a healthy status.

### 4. Open the application

Visit:

http://localhost:8080

The application can be used as a guest or by creating
a player account.

## How to Play

### Voice Controls

1. Open the Play page.
2. Select Voice as the input method.
3. Click Enable Microphone.
4. Allow microphone access when prompted.
5. Adjust microphone sensitivity as needed.
6. Click Start Game.

| Voice Input | Action |
|---|---|
| Quiet | Idle |
| Speaking | Move forward |
| Louder voice | Jump |

### Keyboard Controls

Select Keyboard as the input method.

| Key | Action |
|---|---|
| Right Arrow | Move forward |
| Spacebar | Jump |

Collect bananas, avoid obstacles and jump across gaps
to reach the end of the jungle.

Registered players can save their results and earn XP.

## Database Initialization

MongoDB is initialized automatically when the application
starts with a new database volume.

The initialization script at `mongodb/init.js` creates
the application database user.

Required indexes are initialized by the application.

No manual starter-data import is required. Players
create their accounts through the registration page.

Database contents persist in the Docker named volume
`mongodb_data`.

To stop the application while preserving player data:

```bash
docker compose down
```

To start it again:

```bash
docker compose up -d --wait
```

Avoid using `docker compose down -v`, as this deletes
the database volume and its contents.

## Testing and Code Quality

The project uses Pytest for Python testing, Node.js's
built-in test runner for JavaScript regression tests,
Black for Python formatting and Pylint for static analysis.

The verified local test results for the final gameplay
and UI changes are:

| Test Suite | Tests Passed |
|---|---:|
| Web application | 330 |
| Game engine | 732 |
| JavaScript | 15 |
| Application integration | 5 |
| MongoDB integration | 13 |
| Total | 1095 |

Both custom Python subsystems achieved 100% measured
statement coverage and Pylint scores of 10/10.

The Python coverage results do not represent JavaScript
frontend coverage.

### Python Unit Tests

The Python test suites can be executed in isolated
Docker containers without installing Python
dependencies on the host machine.

Run the following commands from the repository root.

#### Windows PowerShell

Web application:

```powershell
docker run --rm --mount "type=bind,source=$((Get-Location).Path)\web-app,target=/source,readonly" python:3.12-slim-bookworm sh -c "cp -r /source /tmp/web && cd /tmp/web && python -m pip install -r requirements-dev.txt && python -m pytest tests --cov=app --cov=auth --cov=dashboard --cov=levels --cov=mongo --cov=preferences --cov=rankings --cov=results --cov=scoring --cov=data --cov-report=term-missing --cov-fail-under=80 && python -m black --check *.py data/ tests/ && python -m pylint *.py data/"
```

Game engine:

```powershell
docker run --rm --mount "type=bind,source=$((Get-Location).Path)\game-engine,target=/source,readonly" python:3.12-slim-bookworm sh -c "cp -r /source /tmp/engine && cd /tmp/engine && python -m pip install -r requirements-dev.txt && python -m pytest tests --cov=app --cov=generator --cov-report=term-missing --cov-fail-under=80 && python -m black --check app.py generator.py tests/ && python -m pylint app.py generator.py"
```

#### macOS and Linux

Web application:

```bash
docker run --rm --mount "type=bind,source=$(pwd)/web-app,target=/source,readonly" python:3.12-slim-bookworm sh -c "cp -r /source /tmp/web && cd /tmp/web && python -m pip install -r requirements-dev.txt && python -m pytest tests --cov=app --cov=auth --cov=dashboard --cov=levels --cov=mongo --cov=preferences --cov=rankings --cov=results --cov=scoring --cov=data --cov-report=term-missing --cov-fail-under=80 && python -m black --check *.py data/ tests/ && python -m pylint *.py data/"
```

Game engine:

```bash
docker run --rm --mount "type=bind,source=$(pwd)/game-engine,target=/source,readonly" python:3.12-slim-bookworm sh -c "cp -r /source /tmp/engine && cd /tmp/engine && python -m pip install -r requirements-dev.txt && python -m pytest tests --cov=app --cov=generator --cov-report=term-missing --cov-fail-under=80 && python -m black --check app.py generator.py tests/ && python -m pylint app.py generator.py"
```

Both Python test suites enforce a minimum statement
coverage of 80%, followed by formatting and linting
checks.

### JavaScript Tests

With Node.js installed, run from the repository root:

```bash
node --test web-app/tests/game-results.test.js
```

### Integration Tests

See the [integration testing guide](docs/integration-testing.md)
and [MongoDB integration testing guide](web-app/integration_tests/README.md).

## Continuous Integration and Deployment

Monkey Mayhem uses GitHub Actions to automate testing, code quality
checks, container builds, Docker Hub image publishing, and production
deployment to DigitalOcean.

Each custom subsystem has its own CI/CD workflow.

| Workflow | Responsibilities |
| --- | --- |
| [Web App CI/CD](.github/workflows/web-app.yml) | Python unit tests, coverage enforcement, Black formatting, Pylint, JavaScript tests, Docker image build, publishing and deployment |
| [Game Engine CI/CD](.github/workflows/game-engine.yml) | Python unit tests, coverage enforcement, Black formatting, Pylint, Docker image build, publishing and deployment |

Both workflows run on pushes to `main` and pull requests targeting
`main`.

Each custom subsystem requires a minimum of 80% Python code coverage.

### Continuous Integration

Pull requests undergo automated testing, formatting checks, linting
and Docker image builds before changes are merged.

### Continuous Delivery

Successful pushes to `main` publish both custom subsystem images to
Docker Hub using the Git commit SHA and the `latest` tag.

### Continuous Deployment

Both subsystem workflows invoke a shared
[deployment workflow](.github/workflows/deploy.yml) after successfully
publishing their Docker images.

The deployment process:

1. Checks whether the commit is still current.
2. Waits for both subsystem images with the matching commit SHA.
3. Establishes a restricted, authenticated SSH connection to DigitalOcean.
4. Pulls the matching container images.
5. Updates the running services using Docker Compose.
6. Verifies container health and public application readiness.

Deployments are serialized to prevent concurrent updates.

Production credentials and persistent MongoDB storage are preserved
during application updates.

If container startup or application health verification fails,
the server-side deployment script attempts to restore the previous
image versions.

Automated production deployment has been verified through GitHub
Actions.

## Production Deployment

Monkey Mayhem is hosted on a DigitalOcean Droplet running Ubuntu 24.04 LTS.

**Live Application:** https://162.243.238.182

The production environment consists of:

- Docker Engine and Docker Compose
- Flask web application served using Gunicorn
- Python game engine served using Gunicorn
- MongoDB with persistent storage
- Nginx reverse proxy
- Let's Encrypt HTTPS certificate
- Certbot automatic certificate renewal
- UFW firewall

Only SSH, HTTP, and HTTPS are publicly accessible through the server
firewall. The web application's container port is bound to the server's
loopback address, while MongoDB and the game engine remain accessible
only through the internal Docker network.

HTTP requests are redirected to HTTPS. HTTPS provides secure browser
access to the microphone and supports secure authentication sessions.

For production configuration, maintenance, and troubleshooting instructions,
see the [Production Deployment Guide](docs/production-deployment.md).

### Data Persistence

MongoDB uses a named Docker volume to preserve user accounts, game
results, experience points, and preferences across container updates
and server restarts.

Production credentials are stored separately from the source code in
a protected environment configuration file.

All three services are configured to restart automatically following
a server reboot.

### Production Verification

The following checks were performed on the DigitalOcean deployment:

- Successful deployment of all three containerized subsystems
- Successful application health and readiness checks
- Successful procedural level generation
- Successful HTTPS access through Chrome
- Manual production gameplay testing
- Successful certificate renewal simulation
- Successful restricted SSH deployment test
- Successful recovery following a server reboot
- Preservation of existing user accounts and saved game progress
- Successful automated deployment through GitHub Actions
- Successful deployment of matching commit-specific subsystem images

Health endpoints:

- https://162.243.238.182/health
- https://162.243.238.182/ready

## Troubleshooting

Check container status:

```bash
docker compose ps
```

View recent application logs:

```bash
docker compose logs --tail=50 web-app
docker compose logs --tail=50 game-engine
docker compose logs --tail=50 mongodb
```

Rebuild after changing application code:

```bash
docker compose up --build -d --wait
```

For microphone permission errors, check your browser's
site permissions or switch to keyboard mode.

Remote microphone access requires HTTPS.

## Additional Documentation

- [Docker Setup](docs/docker-setup.md)
- [Data Contract](docs/data-contract.md)
- [Authentication Testing](docs/authentication-testing.md)
- [Integration Testing](docs/integration-testing.md)
- [Level Generation API](docs/levels-api.md)
- [Preferences API](docs/preferences-api.md)
- [Rankings](docs/rankings.md)
- [Results API](docs/results-api.md)
- [Production Deployment](docs/production-deployment.md)
- [Asset Credits](ASSET_CREDITS.md)

---

Developed by Smart Monkeys | NYU Software Engineering | Fall 2026