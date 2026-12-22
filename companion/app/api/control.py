"""Stop whatever the Companion is busy with, so the next request can run."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from ..security import require_token

# No one_at_a_time here: this must work while a story is being processed.
router = APIRouter(dependencies=[Depends(require_token)])


@router.post("/cancel")
async def cancel(request: Request) -> dict[str, bool]:
    stopped_jobs = request.app.state.jobs.cancel_all()
    task = request.app.state.busy_task
    if task is not None and not task.done():
        task.cancel()
        return {"cancelled": True}
    request.app.state.busy_task = None
    return {"cancelled": stopped_jobs > 0}
