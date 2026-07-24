# syntax=docker/dockerfile:1
# Build stage
FROM oven/bun:alpine AS builder

WORKDIR /app

# Install dependencies (cached layer)
RUN --mount=type=bind,source=package.json,target=package.json \
    --mount=type=bind,source=bun.lock,target=bun.lock \
    --mount=type=cache,target=/root/.bun/install/cache \
    bun install --frozen-lockfile

# Copy source and build
COPY . .

# Build arguments with defaults
ARG PUBLIC_API_URL=/api

# Set env variables for the build from build args
ENV PUBLIC_API_URL=${PUBLIC_API_URL}

RUN bun run build

# Production stage
FROM nginx:alpine

# Copy static build output
COPY --from=builder /app/build /usr/share/nginx/html

# Copy custom Nginx configuration for routing
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
