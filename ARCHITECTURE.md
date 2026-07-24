# Pasto Architecture & System Design

This document describes the high-level architecture, purpose, and tech stack of the **Pasto** recipe application for the benefit of future developers and AI agents.

## Purpose & Overview
Pasto is a recipe management application that allows users to store, scale, organize, and view recipes. It includes authentication/identity management, a web frontend, and a RESTful backend API.

## High-Level Architecture
The system consists of the following components running locally under a reverse proxy:

```mermaid
graph TD
    Client[Web Browser] -->|pasto.localhost| Caddy[Caddy Reverse Proxy]
    Client -->|identity.localhost| Caddy
    
    Caddy -->|/api/*| FastAPI[FastAPI Backend]
    Caddy -->|/| SvelteKit[SvelteKit Frontend]
    Caddy -->|/| PocketID[Pocket ID OIDC Provider]
    
    FastAPI -->|SQLite| DB[(pasto.db)]
```

### Component Details

1. **Reverse Proxy (Caddy)**:
   - Configured in: [Caddyfile](file:///Users/nathan/Local/pasto/Caddyfile)
   - Purpose: Routes incoming local requests based on domain and path.
   - Mappings:
     - `identity.localhost` -> Routes to the Pocket ID identity container (`pocket-id:1411`).
     - `pasto.localhost/api/*` -> Routes to the FastAPI backend service (`localhost:8000`).
     - `pasto.localhost/*` -> Routes to the SvelteKit frontend dev server (`localhost:5173`).

2. **Frontend (SvelteKit)**:
   - Location: [app/](file:///Users/nathan/Local/pasto/app)
   - Tech Stack: SvelteKit, TypeScript, Bun, Vite.
   - Port: `5173`
   - Purpose: User interface for viewing, creating, and scaling recipes.

3. **Backend (FastAPI)**:
   - Location: [server/](file:///Users/nathan/Local/pasto/server)
   - Tech Stack: Python 3.10+, FastAPI, SQLModel, uv.
   - Port: `8000`
   - Database: SQLite database stored in `pasto.db`.
   - Purpose: Exposes REST APIs, manages database interactions, and integrates with the authentication system.

4. **Identity Provider (Pocket ID)**:
   - Deployment: Run as a Docker container.
   - Purpose: Handles OpenID Connect (OIDC) identity authentication for user login.
   - Authentication Configuration: OIDC settings (`OIDC_ISSUER`, `OIDC_CLIENT_ID`) are configured on the FastAPI backend and dynamically retrieved by the SvelteKit frontend at runtime via `/api/v1/auth/config`, allowing environment-agnostic frontend builds.

## Staging & Local Execution
The local staging environment is orchestrated using the [dev.sh](file:///Users/nathan/Local/pasto/dev.sh) script, which:
1. Boots Pocket ID and Caddy in the background via Docker Compose ([compose.yml](file:///Users/nathan/Local/pasto/compose.yml)).
2. Starts the local FastAPI development server under `uv`.
3. Starts the local SvelteKit development server under `bun`.
