"""
FastAPI entrypoint.

Wires up:
- Structured JSON logging
- Request-ID middleware
- CORS + basic security headers
- Lifespan for graceful shutdown (drains in-flight background jobs)
"""

from dotenv import load_dotenv
load_dotenv()

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from logging_config import configure_logging
from middleware import RequestIDMiddleware, install_request_id_log_filter
from router import router
from job_store import job_store

configure_logging()
install_request_id_log_filter()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup / shutdown hooks. Drain background jobs on shutdown."""
    logger.info("app_startup")
    yield
    logger.info("app_shutdown_begin")
    await job_store.drain(timeout=10.0)
    logger.info("app_shutdown_complete")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach a minimal set of security headers to every response."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response


app = FastAPI(
    title="Deploying AI Applications with FastAPI and Docker",
    description=(
        "Production-ready FastAPI patterns for AI apps: streaming SSE endpoints, "
        "async background tasks, CORS, multi-stage Docker builds, health checks, "
        "graceful shutdown, structured logging, and request ID tracing."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Order matters: outermost is added last. Request-ID runs first so its
# context is available to everything below it.
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)
app.add_middleware(RequestIDMiddleware)

app.include_router(router)


@app.get("/")
async def root():
    return {
        "service": "fastapi-ai-deployment-patterns",
        "docs": "/docs",
        "health": {
            "live": "/deploy-patterns/health/live",
            "ready": "/deploy-patterns/health/ready",
        },
    }
