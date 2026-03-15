import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_session
from app.models.context_document import ContextDocument
from app.schemas.context_document import (
    ContextDocumentCreate,
    ContextDocumentUpdate,
    ContextDocumentResponse,
)

router = APIRouter(prefix="/api/context-documents", tags=["context-library"])


@router.post("", status_code=201, response_model=ContextDocumentResponse)
async def create_document(
    body: ContextDocumentCreate,
    session: AsyncSession = Depends(get_session),
):
    doc = ContextDocument(**body.model_dump())
    session.add(doc)
    await session.commit()
    await session.refresh(doc)
    return ContextDocumentResponse(**doc.model_dump())


@router.get("", response_model=list[ContextDocumentResponse])
async def list_documents(
    tag: str | None = Query(None),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(ContextDocument).order_by(ContextDocument.created_at.desc())
    )
    docs = result.scalars().all()

    if tag is not None:
        docs = [d for d in docs if tag in (d.tags or [])]

    return [ContextDocumentResponse(**d.model_dump()) for d in docs]


@router.get("/{doc_id}", response_model=ContextDocumentResponse)
async def get_document(
    doc_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
):
    doc = await session.get(ContextDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return ContextDocumentResponse(**doc.model_dump())


@router.patch("/{doc_id}", response_model=ContextDocumentResponse)
async def update_document(
    doc_id: uuid.UUID,
    body: ContextDocumentUpdate,
    session: AsyncSession = Depends(get_session),
):
    doc = await session.get(ContextDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    update_data = body.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(doc, key, value)
    doc.updated_at = datetime.now(timezone.utc)

    session.add(doc)
    await session.commit()
    await session.refresh(doc)
    return ContextDocumentResponse(**doc.model_dump())


@router.delete("/{doc_id}", status_code=204)
async def delete_document(
    doc_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
):
    doc = await session.get(ContextDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await session.delete(doc)
    await session.commit()
