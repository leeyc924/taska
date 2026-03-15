import uuid

from pydantic import BaseModel


class GenerateRequest(BaseModel):
    task_description: str


class SuggestedStep(BaseModel):
    agent_id: uuid.UUID
    order: int
    rationale: str


class GenerateResponse(BaseModel):
    steps: list[SuggestedStep]
