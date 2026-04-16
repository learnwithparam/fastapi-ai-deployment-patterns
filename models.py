"""
Pydantic models for the deployment-patterns API.

- ChatRequest: input for the streaming chat endpoint
- JobStart: input to enqueue a background job
- JobStatus: current state of a background job
"""

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """A chat prompt for the SSE streaming endpoint."""
    prompt: str = Field(..., min_length=1, description="User prompt to send to the LLM")
    system: Optional[str] = Field(
        default=None,
        description="Optional system prompt to steer the model",
    )


class JobStart(BaseModel):
    """Kick off a background job with a prompt payload."""
    prompt: str = Field(..., min_length=1)
    delay_seconds: float = Field(
        default=0.0,
        ge=0.0,
        le=30.0,
        description="Simulated work delay, useful for demoing polling",
    )


JobState = Literal["pending", "running", "done", "failed"]


class JobStatus(BaseModel):
    """Background job status returned by GET /jobs/{job_id}."""
    id: str
    state: JobState
    result: Optional[Any] = None
    error: Optional[str] = None
