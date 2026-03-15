import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import StepExecution
from app.schemas.execution import (
    AutoScoreResponse,
    ScoreRequest,
    StepExecutionResponse,
)

router = APIRouter(tags=["scoring"])


def _extract_output_text(execution: StepExecution) -> str:
    """Extract text content from step execution output context."""
    if not execution.output_context:
        return ""
    return str(execution.output_context.get("text", ""))


def _heuristic_score(output_text: str) -> float:
    """Simple heuristic placeholder: score = min(1.0, len(text) / 500)."""
    return min(1.0, len(output_text) / 500)


@router.post(
    "/api/step-executions/{execution_id}/score",
    response_model=StepExecutionResponse,
)
async def set_manual_score(
    execution_id: uuid.UUID,
    body: ScoreRequest,
    session: AsyncSession = Depends(get_session),
):
    se = await session.get(StepExecution, execution_id)
    if not se:
        raise HTTPException(status_code=404, detail="Step execution not found")

    se.quality_score = body.score
    se.score_source = body.source
    session.add(se)
    await session.commit()
    await session.refresh(se)

    return StepExecutionResponse(**se.model_dump())


@router.post(
    "/api/step-executions/{execution_id}/auto-score",
    response_model=AutoScoreResponse,
)
async def auto_score(
    execution_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
):
    se = await session.get(StepExecution, execution_id)
    if not se:
        raise HTTPException(status_code=404, detail="Step execution not found")

    output_text = _extract_output_text(se)
    score = _heuristic_score(output_text)

    se.quality_score = score
    se.score_source = "llm_judge"
    se.score_details = {"output_length": len(output_text), "method": "heuristic"}
    session.add(se)
    await session.commit()
    await session.refresh(se)

    return AutoScoreResponse(
        score=score,
        source="llm_judge",
        details={"output_length": len(output_text), "method": "heuristic"},
    )
