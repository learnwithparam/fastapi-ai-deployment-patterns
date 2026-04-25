# Deploying AI Applications with FastAPI and Docker

![learnwithparam.com](https://www.learnwithparam.com/ai-bootcamp/opengraph-image)

Production-ready FastAPI patterns for AI apps: streaming SSE endpoints, async background tasks, CORS, multi-stage Docker builds, health checks, graceful shutdown, structured logging, and request ID tracing.

> Start learning at [learnwithparam.com](https://learnwithparam.com). Regional pricing available with discounts of up to 60%.

## What You'll Learn

- SSE streaming for LLM token-by-token responses with heartbeat and cancellation handling
- Async background tasks with a status-polling endpoint
- CORS configuration plus a small set of baseline security headers
- Liveness versus readiness health probes, and why they behave differently
- Multi-stage Dockerfile that ships a slim runtime image
- Structured JSON logging with request IDs threaded through every log line
- Graceful shutdown hooks that drain in-flight background work

## Tech Stack

- **FastAPI** - High-performance async Python web framework
- **Uvicorn** - ASGI server with graceful shutdown support
- **Pydantic** - Typed request and response validation
- **SSE (Server-Sent Events)** - Streaming LLM tokens to the browser
- **asyncio** - Background tasks and the in-memory job store
- **LLM Provider Pattern** - Supports OpenRouter, Fireworks, Gemini, OpenAI
- **python-json-logger** - Structured JSON logs
- **Docker** - Multi-stage container build with HEALTHCHECK

## Getting Started

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (installed automatically by `make setup`)
- An API key from any supported LLM provider

### Quick Start

```bash
# One command to set up and run
make dev

# Or step by step:
make setup          # Create .env and install dependencies
# Edit .env with your API key
make run            # Start the FastAPI server
```

### With Docker

```bash
make build          # Build the multi-stage Docker image
make up             # Start the container
make logs           # View JSON logs
make down           # Stop the container
```

### API Documentation

Once running, open [http://localhost:8000/docs](http://localhost:8000/docs) for the interactive Swagger UI.

Key endpoints:

- `GET  /deploy-patterns/health/live` - liveness probe
- `GET  /deploy-patterns/health/ready` - readiness probe
- `POST /deploy-patterns/chat/stream` - SSE token stream
- `POST /deploy-patterns/jobs` - enqueue a background job
- `GET  /deploy-patterns/jobs/{id}` - poll job status

## Challenges

Work through these incrementally to build the full deployment-ready API:

1. **Streaming SSE with Heartbeat** - Stream LLM tokens to the client and keep connections alive through proxies
2. **Background Job Queue** - Kick off async work and expose a status polling endpoint
3. **CORS and Security Middleware** - Safe cross-origin defaults plus baseline security headers
4. **Liveness vs Readiness Probes** - Two health endpoints for two very different orchestration decisions
5. **Request-ID Middleware and JSON Logs** - One trace id per request, threaded through every log record
6. **Multi-Stage Dockerfile** - Build deps in one stage, ship a slim runtime in another, with a compose healthcheck
7. **Graceful Shutdown** - Drain in-flight background tasks inside a FastAPI lifespan on SIGTERM

## Makefile Targets

```
make help           Show all available commands
make setup          Initial setup (create .env, install deps)
make dev            Setup and run (one command!)
make run            Start FastAPI server
make build          Build Docker image
make up             Start container
make down           Stop container
make clean          Remove venv and cache
```

## Learn more

- Start the course: [learnwithparam.com/courses/fastapi-ai-deployment-patterns](https://www.learnwithparam.com/courses/fastapi-ai-deployment-patterns)
- AI Bootcamp for Software Engineers: [learnwithparam.com/ai-bootcamp](https://www.learnwithparam.com/ai-bootcamp)
- All courses: [learnwithparam.com/courses](https://www.learnwithparam.com/courses)
