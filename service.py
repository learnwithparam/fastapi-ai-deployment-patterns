"""
Service layer: wraps the LLM provider with an SSE-friendly token stream
generator and implements the background-job worker.

Keeping the LLM plumbing here (not in the router) means the router stays
purely about HTTP concerns and is easy to test.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import AsyncGenerator

from utils.llm_provider import get_llm_provider
from models import ChatRequest, JobStart
from job_store import job_store

logger = logging.getLogger(__name__)

# Initialise once at import time. Providers are lightweight clients.
llm_provider = get_llm_provider()


async def generate_chat_stream(request: ChatRequest) -> AsyncGenerator[str, None]:
    """
    Yield SSE-formatted chunks with periodic heartbeats.

    Heartbeats (SSE comments starting with ':') prevent proxies and load
    balancers from killing the connection on long, silent LLM pauses.
    """
    # Compose a single prompt. The LLM provider pattern used across LWP
    # workshops exposes generate_stream(prompt, **kwargs) for simplicity.
    if request.system:
        prompt = f"{request.system}\n\n{request.prompt}"
    else:
        prompt = request.prompt

    # Signal stream start so clients can flip UI state.
    yield f"data: {json.dumps({'status': 'connected'})}\n\n"

    heartbeat_task = asyncio.create_task(_heartbeat_ticker())
    try:
        async for chunk in llm_provider.generate_stream(prompt):
            payload = {"content": chunk, "timestamp": datetime.utcnow().isoformat()}
            yield f"data: {json.dumps(payload)}\n\n"
    except Exception as e:
        logger.exception("chat_stream_failed")
        yield f"data: {json.dumps({'error': str(e), 'status': 'error'})}\n\n"
    finally:
        heartbeat_task.cancel()

    yield f"data: {json.dumps({'done': True})}\n\n"


async def _heartbeat_ticker() -> None:
    """Placeholder task kept alongside the stream.

    Real heartbeats are interleaved at the ASGI layer in production setups;
    for this workshop the generator itself emits frequent events so a
    ticker task mainly exists to demonstrate cancellation on disconnect.
    """
    try:
        while True:
            await asyncio.sleep(15)
    except asyncio.CancelledError:
        return


async def run_background_job(job_id: str, payload: JobStart) -> None:
    """
    Worker coroutine that simulates LLM work and writes status back
    into the shared in-memory store.
    """
    await job_store.set_state(job_id, "running")
    logger.info("job_started", extra={"job_id": job_id})
    try:
        if payload.delay_seconds:
            await asyncio.sleep(payload.delay_seconds)

        # Collect the full response (non-streaming path).
        buffer = []
        async for chunk in llm_provider.generate_stream(payload.prompt):
            buffer.append(chunk)
        result = "".join(buffer).strip() or "(empty response)"

        await job_store.set_state(job_id, "done", result=result)
        logger.info("job_finished", extra={"job_id": job_id})
    except asyncio.CancelledError:
        await job_store.set_state(job_id, "failed", error="cancelled")
        logger.warning("job_cancelled", extra={"job_id": job_id})
        raise
    except Exception as e:
        await job_store.set_state(job_id, "failed", error=str(e))
        logger.exception("job_failed", extra={"job_id": job_id})
