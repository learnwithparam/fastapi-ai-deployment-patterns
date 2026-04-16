"""
APIRouter for the deployment-patterns workshop.

Exposes:
- GET  /deploy-patterns/health/live   -> liveness probe (is the process up?)
- GET  /deploy-patterns/health/ready  -> readiness probe (are deps OK?)
- POST /deploy-patterns/chat/stream   -> SSE token-by-token LLM stream
- POST /deploy-patterns/jobs          -> enqueue background job
- GET  /deploy-patterns/jobs/{id}     -> poll job status
"""

import asyncio
import logging
import os

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from models import ChatRequest, JobStart, JobStatus
from service import generate_chat_stream, run_background_job, llm_provider
from job_store import job_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/deploy-patterns", tags=["deploy-patterns"])


@router.get("/health/live")
async def liveness():
    """
    Liveness: is the process alive and responsive?
    Must be cheap (no external calls). Container orchestrators restart
    the pod if this fails.
    """
    return {"status": "alive"}


@router.get("/health/ready")
async def readiness():
    """
    Readiness: are all dependencies wired up so we can serve traffic?
    Kubernetes pulls the pod out of the Service's endpoint list while
    readiness is failing, without restarting it.
    """
    checks = {
        "llm_provider": llm_provider is not None,
        "llm_api_key_set": bool(
            os.getenv("OPENROUTER_API_KEY")
            or os.getenv("FIREWORKS_API_KEY")
            or os.getenv("GEMINI_API_KEY")
            or os.getenv("OPENAI_API_KEY")
        ),
    }
    ready = all(checks.values())
    if not ready:
        raise HTTPException(status_code=503, detail={"status": "not_ready", "checks": checks})
    return {"status": "ready", "checks": checks}


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """SSE endpoint that streams LLM tokens as they arrive."""
    return StreamingResponse(
        generate_chat_stream(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/jobs", response_model=JobStatus)
async def create_job(payload: JobStart):
    """Enqueue a background job and return its initial pending status."""
    job_id = await job_store.create()
    task = asyncio.create_task(run_background_job(job_id, payload))
    await job_store.register_task(job_id, task)
    status = await job_store.get(job_id)
    if not status:
        raise HTTPException(status_code=500, detail="job_store lost the job")
    return status


@router.get("/jobs/{job_id}", response_model=JobStatus)
async def get_job(job_id: str):
    """Poll the current state of a background job."""
    status = await job_store.get(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="job not found")
    return status
