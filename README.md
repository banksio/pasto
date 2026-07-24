# Pasto

Pasto is a recipe management application that allows users to store, scale, organize, and view recipes. It includes authentication/identity management, a web frontend, and a RESTful backend API.

## Architecture & System Design
Please see the [Architecture Document](ARCHITECTURE.md) for a detailed overview of the system, including component interactions, the tech stack (SvelteKit + FastAPI), and deployment specifics.

## Quick Start
The project uses Docker Compose for development and production deployments.

To start the development environment:
```bash
./scripts/dev.sh
```

To build Docker images:
```bash
./scripts/build-docker.sh
```

## Repository Structure
- `/app` - SvelteKit frontend application.
- `/server` - FastAPI backend application.
- `/scripts` - Automation scripts for development and building, including:
  - `dev.sh` – Starts development environment.
  - `build-docker.sh` – Builds Docker images.
  - `ARCHITECTURE.md` - System design and technical specs.
  - `compose.yml` - Docker Compose configuration.

## Configuration Files

- `Caddyfile` – Caddy reverse proxy configuration.
- `Caddyfile.snippet` – Additional Caddy directives.
- `.env.example` – Example environment file for local development.
- `.gitignore` – Standard ignore patterns for the project.
