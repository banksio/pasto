import logging
import time
import tomllib
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import backfill_recipe_images, create_db_and_tables
from app.logging_config import setup_logging
from app.routers.images import router as images_router
from app.routers.recipes import router as recipes_router
from app.routers.users import router as users_router

# Initialize standard logging configuration
setup_logging(settings.log_level)
logger = logging.getLogger("pasto")


def get_version() -> str:
    """
    Dynamically retrieve backend version from pyproject.toml
    """
    try:
        pyproject_path = Path(__file__).resolve().parent.parent / "pyproject.toml"
        if pyproject_path.exists():
            with open(pyproject_path, "rb") as f:
                data = tomllib.load(f)
                return data.get("project", {}).get("version", "0.1.0")
    except Exception as e:
        logger.warning("Could not read version from pyproject.toml: %s", e)
    return "0.1.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    logger.info("Starting Pasto API backend...")
    create_db_and_tables()
    logger.info("Database initialized and tables verified.")
    backfill_recipe_images()
    yield
    # Shutdown actions
    logger.info("Shutting down Pasto API backend...")


app = FastAPI(
    title="Pasto API",
    description="The recipe and cookbook backend API service",
    version=get_version(),
    lifespan=lifespan,
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """
    HTTP middleware to log details of incoming requests, their response statuses,
    execution latency, and trace any uncaught exceptions.
    """
    start_time = time.perf_counter()
    method = request.method
    path = request.url.path
    client_host = request.client.host if request.client else "unknown"

    logger.info("Incoming request: %s %s (Client: %s)", method, path, client_host)

    try:
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.info(
            "Request completed: %s %s - Status: %d - Latency: %.2fms",
            method,
            path,
            response.status_code,
            duration_ms,
        )
        return response
    except Exception as e:
        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.error(
            "Request failed: %s %s - Error: %s - Latency: %.2fms",
            method,
            path,
            str(e),
            duration_ms,
            exc_info=True,
        )
        raise


# CORS configuration
# Allows requests from local SvelteKit frontend (via Caddy SSL and host direct proxying)
origins = [
    "https://pasto.localhost",
    "http://localhost:5173",  # Local fallback for direct testing
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routers (accessible at /api/v1/... through Caddy forwarding)
app.include_router(recipes_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(images_router, prefix="/api/v1")


@app.get("/api/v1/version")
def get_version_endpoint() -> dict[str, str]:
    return {"version": get_version()}


@app.get("/api/v1/auth/config")
def get_auth_config_endpoint() -> dict[str, str]:
    """
    Expose runtime OIDC configuration parameters for frontend initialization.
    """
    return {
        "authority": settings.oidc_issuer,
        "client_id": settings.oidc_client_id,
        "oidc_issuer": settings.oidc_issuer,
        "oidc_client_id": settings.oidc_client_id,
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}
