import re

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_session
from app.models.agent import Agent
from app.schemas.workflow_generate import (
    GenerateRequest,
    GenerateResponse,
    SuggestedStep,
)

router = APIRouter(prefix="/api/workflows", tags=["workflow-generate"])

# Common stop words to exclude from keyword matching
_STOP_WORDS = frozenset({
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "is", "it", "you", "that", "this", "with", "as", "be", "are",
    "was", "were", "been", "have", "has", "had", "do", "does", "did",
    "will", "would", "could", "should", "may", "might", "can",
})

_WORD_RE = re.compile(r"[a-z]+")


def _extract_keywords(text: str) -> set[str]:
    """Extract meaningful lowercase words from text, excluding stop words."""
    words = set(_WORD_RE.findall(text.lower()))
    return words - _STOP_WORDS


def _build_rationale(agent_name: str, matching_words: set[str]) -> str:
    """Build a human-readable rationale for why an agent was suggested."""
    words_str = ", ".join(sorted(matching_words))
    return f"Agent '{agent_name}' matches on keywords: {words_str}"


@router.post("/generate", response_model=GenerateResponse)
async def generate_workflow(
    body: GenerateRequest,
    session: AsyncSession = Depends(get_session),
) -> GenerateResponse:
    task_keywords = _extract_keywords(body.task_description)
    if not task_keywords:
        return GenerateResponse(steps=[])

    result = await session.execute(
        select(Agent).where(Agent.deleted_at == None)  # noqa: E711
    )
    agents = result.scalars().all()

    scored: list[tuple[int, Agent, set[str]]] = []
    for agent in agents:
        prompt_keywords = _extract_keywords(agent.system_prompt)
        matching = task_keywords & prompt_keywords
        score = len(matching)
        if score > 0:
            scored.append((score, agent, matching))

    # Sort by score descending for better ordering
    scored.sort(key=lambda item: item[0], reverse=True)

    steps = [
        SuggestedStep(
            agent_id=agent.id,
            order=idx + 1,
            rationale=_build_rationale(agent.name, matching),
        )
        for idx, (_, agent, matching) in enumerate(scored)
    ]

    return GenerateResponse(steps=steps)
