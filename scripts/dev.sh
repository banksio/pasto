#!/bin/bash

# Parse command line arguments
PREVIEW_MODE=false
for arg in "$@"; do
    if [ "$arg" = "--preview" ] || [ "$arg" = "-p" ] || [ "$arg" = "--test-cache" ]; then
        PREVIEW_MODE=true
    fi
done

# Ensure script stops if any setup command fails
set -e

# Cleanup function to kill background jobs and bring down docker containers
cleanup() {
    echo ""
    echo "=== Shutting down Pasto development servers ==="
    # Kill all background jobs started by this shell
    jobs -p | xargs kill 2>/dev/null || true
    
    echo "Stopping local Caddy server..."
    sudo caddy stop 2>/dev/null || true

    echo "Stopping Docker staging containers..."
    docker compose down
    echo "Cleanup complete. Goodbye!"
}

# Trap exit signals and run cleanup
trap cleanup EXIT SIGINT SIGTERM

echo "=== Starting Pasto Local Staging Environment ==="

# 1. Build frontend if running in preview/cache-test mode
if [ "$PREVIEW_MODE" = "true" ]; then
    echo "Building SvelteKit frontend for preview/offline caching..."
    (cd app && bun run build)
fi

# 2. Start Docker compose containers
echo "Booting staging containers (Pocket ID)..."
docker compose up -d

# 3. Start local Caddy server on host (requires sudo to bind to ports 80 and 443)
echo "Starting local Caddy server (requires sudo)..."
sudo caddy start --config Caddyfile

# Disable immediate exit on error for background jobs
set +e

# 4. Start Python FastAPI backend locally
echo "Starting FastAPI backend (running on port 8000)..."
(cd server && PYTHONPATH=. uv run fastapi dev) &

# 5. Start SvelteKit frontend locally
if [ "$PREVIEW_MODE" = "true" ]; then
    echo "Starting SvelteKit frontend in PREVIEW mode (running on port 5173)..."
    (cd app && bun run preview -- --port 5173) &
else
    echo "Starting SvelteKit frontend in DEVELOPMENT mode (running on port 5173)..."
    (cd app && bun run dev) &
fi

# Wait for background jobs to finish
wait
