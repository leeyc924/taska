from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_session
from app.models.execution import StepExecution

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/tokens-today")
async def tokens_today(session: AsyncSession = Depends(get_session)):
    today_start = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    result = await session.execute(
        select(StepExecution).where(StepExecution.started_at >= today_start)
    )
    executions = result.scalars().all()

    total_input = sum(
        e.token_usage.get("input_tokens", 0) for e in executions
    )
    total_output = sum(
        e.token_usage.get("output_tokens", 0) for e in executions
    )
    total_cost = sum(e.estimated_cost or 0 for e in executions)

    return {
        "total_input_tokens": total_input,
        "total_output_tokens": total_output,
        "estimated_cost": round(total_cost, 4),
    }
