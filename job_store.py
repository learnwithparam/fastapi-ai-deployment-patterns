"""
In-memory async job store with a lock and a graceful-shutdown drain helper.

For a teachable repo we keep everything in-process. In production you would
swap this for Redis, Postgres, or a real queue (Celery, RQ, Arq). The
interface, and the graceful-drain behaviour, would be the same.
"""

import asyncio
import logging
import uuid
from typing import Any, Dict, Optional

from models import JobState, JobStatus

logger = logging.getLogger(__name__)


class JobStore:
    def __init__(self) -> None:
        self._jobs: Dict[str, JobStatus] = {}
        self._tasks: Dict[str, asyncio.Task] = {}
        self._lock = asyncio.Lock()

    async def create(self) -> str:
        job_id = str(uuid.uuid4())
        async with self._lock:
            self._jobs[job_id] = JobStatus(id=job_id, state="pending")
        return job_id

    async def register_task(self, job_id: str, task: asyncio.Task) -> None:
        async with self._lock:
            self._tasks[job_id] = task

    async def set_state(
        self,
        job_id: str,
        state: JobState,
        result: Optional[Any] = None,
        error: Optional[str] = None,
    ) -> None:
        async with self._lock:
            current = self._jobs.get(job_id)
            if not current:
                return
            self._jobs[job_id] = JobStatus(
                id=job_id,
                state=state,
                result=result if result is not None else current.result,
                error=error if error is not None else current.error,
            )

    async def get(self, job_id: str) -> Optional[JobStatus]:
        async with self._lock:
            return self._jobs.get(job_id)

    async def drain(self, timeout: float = 10.0) -> None:
        """
        Wait for in-flight tasks to finish, up to `timeout` seconds.
        Called from the FastAPI lifespan on shutdown so Docker's SIGTERM
        does not cut running jobs off mid-flight.
        """
        async with self._lock:
            pending = [t for t in self._tasks.values() if not t.done()]

        if not pending:
            return

        logger.info("draining_jobs", extra={"pending": len(pending), "timeout": timeout})
        try:
            await asyncio.wait_for(
                asyncio.gather(*pending, return_exceptions=True),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            logger.warning("drain_timeout", extra={"pending": len(pending)})


job_store = JobStore()
