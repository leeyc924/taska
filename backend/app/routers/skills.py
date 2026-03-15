"""API router for listing installed Claude skills."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.services.skill_scanner import scan_skills

router = APIRouter(prefix="/api/skills", tags=["skills"])


class SkillResponse(BaseModel):
    id: str
    name: str
    description: str


class SkillCategoryResponse(BaseModel):
    name: str
    skills: list[SkillResponse]


class SkillsListResponse(BaseModel):
    categories: list[SkillCategoryResponse]


@router.get("", response_model=SkillsListResponse)
async def list_skills() -> SkillsListResponse:
    """Return all installed skills grouped by category."""
    categories = scan_skills()
    return SkillsListResponse(
        categories=[
            SkillCategoryResponse(
                name=cat.name,
                skills=[
                    SkillResponse(id=s.id, name=s.name, description=s.description)
                    for s in cat.skills
                ],
            )
            for cat in categories
        ]
    )
