# Build stage
FROM ghcr.io/astral-sh/uv:python3.14-alpine AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Install build dependencies needed for compiling extensions on Alpine
RUN apk add --no-cache gcc g++ musl-dev python3-dev libffi-dev openjpeg-dev zlib-dev libjpeg-turbo-dev lcms2-dev libwebp-dev libpng-dev tiff-dev

# Install dependencies first (cached layer)
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project --no-dev

# Copy source and sync the project
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# Final stage
FROM python:3.14-alpine

WORKDIR /app

# Install runtime dependencies and libjxl-tools for cjxl JPEG-XL CLI encoder
RUN apk add --no-cache libstdc++ openjpeg zlib libjpeg-turbo lcms2 libwebp libpng tiff libjxl-tools

# Copy virtual environment and source code
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/app /app/app
COPY --from=builder /app/pyproject.toml /app/pyproject.toml

# Place venv in PATH and set PYTHONPATH
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app"

EXPOSE 8000

# Run the FastAPI app in production mode
CMD ["fastapi", "run", "app/main.py", "--port", "8000", "--host", "0.0.0.0"]
