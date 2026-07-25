#!/bin/bash

# Exit immediately if any command fails
set -e

# Change to the root directory of the project
cd "$(dirname "$0")/.."

# Extract the actual version tags from the respective project files (they may diverge)
FRONTEND_VERSION=$(grep -E '"version"[[:space:]]*:[[:space:]]*"' app/package.json | cut -d '"' -f 4)
BACKEND_VERSION=$(grep -E '^version[[:space:]]*=[[:space:]]*"' server/pyproject.toml | cut -d '"' -f 2)

# Fallbacks if parsing fails
FRONTEND_VERSION=${FRONTEND_VERSION:-"0.9.1"}
BACKEND_VERSION=${BACKEND_VERSION:-"0.6.0"}

# Default configuration settings
API_URL=${PUBLIC_API_URL:-"/api"}
EXPORT_TAR=0

while [[ "$#" -gt 0 ]]; do
    case $1 in
        --export) EXPORT_TAR=1 ;;
        --api-url) API_URL="$2"; shift ;;
        *) echo "Unknown parameter passed: $1"; exit 1 ;;
    esac
    shift
done

echo "=========================================="
echo "Building Pasto Docker images"
echo "------------------------------------------"
echo "Frontend Version: $FRONTEND_VERSION"
echo "Backend Version:  $BACKEND_VERSION"
echo "API URL:          $API_URL"
echo "Export to tar:    $( [ "$EXPORT_TAR" -eq 1 ] && echo "Yes" || echo "No" )"
echo "=========================================="

# 1. Build frontend and backend images simultaneously
echo "Building pasto-frontend:$FRONTEND_VERSION and pasto-backend:$BACKEND_VERSION in parallel..."
docker buildx build \
  --build-arg PUBLIC_API_URL="$API_URL" \
  --load \
  -t pasto-frontend:$FRONTEND_VERSION \
  app/ &
FRONTEND_PID=$!

docker buildx build \
  --load \
  -t pasto-backend:$BACKEND_VERSION \
  server/ &
BACKEND_PID=$!

wait $FRONTEND_PID
wait $BACKEND_PID

echo "------------------------------------------"
echo "Build complete!"
echo "Images created:"
echo " - pasto-frontend:$FRONTEND_VERSION"
echo " - pasto-backend:$BACKEND_VERSION"

if [ "$EXPORT_TAR" -eq 1 ]; then
    echo "------------------------------------------"
    echo "Exporting images to pasto-images.tar.gz..."
    docker save pasto-frontend:$FRONTEND_VERSION pasto-backend:$BACKEND_VERSION | gzip > pasto-images.tar.gz
    echo "Created: pasto-images.tar.gz"
fi

echo "=========================================="
