from typing import Annotated, Any

from arq.connections import ArqRedis
from arq.jobs import Job, JobStatus
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.api.deps import get_current_user
from app.models.user import User
from app.workers.queue import get_task_queue

router = APIRouter(prefix="/jobs", tags=["Jobs"])


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    result: Any = None


@router.get("/{job_id}", response_model=JobStatusResponse)
async def get_job_status(
    job_id: str,
    _: Annotated[User, Depends(get_current_user)],
    queue: Annotated[ArqRedis | None, Depends(get_task_queue)],
):
    if queue is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Background task queue is currently unavailable",
        )

    job = Job(job_id=job_id, redis=queue)
    job_status = await job.status()
    if job_status == JobStatus.not_found:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    result = None
    if job_status == JobStatus.complete:
        info = await job.result_info()
        result = info.result if info is not None else None

    return JobStatusResponse(
        job_id=job_id,
        status=job_status.value,
        result=result,
    )
