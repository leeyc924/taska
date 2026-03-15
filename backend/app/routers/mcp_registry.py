# backend/app/routers/mcp_registry.py
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_session
from app.models.mcp_server import McpServer
from app.schemas.mcp_server import McpServerCreate, McpServerResponse, McpSearchResult

registry_router = APIRouter(prefix="/api/mcp-registry", tags=["mcp-registry"])
servers_router = APIRouter(prefix="/api/mcp-servers", tags=["mcp-servers"])


@registry_router.get("/search", response_model=list[McpSearchResult])
async def search_registry(q: str = Query("")):
    if not q.strip():
        return []
    return [
        McpSearchResult(
            registry_id=f"{q}-server-1",
            name=f"{q} Server",
            description=f"A mock MCP server for {q}",
            url=f"https://mcp-registry.example.com/{q}-server-1",
        ),
        McpSearchResult(
            registry_id=f"{q}-server-2",
            name=f"{q} Server Pro",
            description=f"A premium mock MCP server for {q}",
            url=f"https://mcp-registry.example.com/{q}-server-2",
        ),
    ]


@servers_router.post("", status_code=201, response_model=McpServerResponse)
async def install_server(
    body: McpServerCreate, session: AsyncSession = Depends(get_session)
):
    server = McpServer(**body.model_dump())
    session.add(server)
    await session.commit()
    await session.refresh(server)
    return McpServerResponse(**server.model_dump())


@servers_router.get("", response_model=list[McpServerResponse])
async def list_servers(session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(McpServer).order_by(McpServer.installed_at.desc())
    )
    servers = result.scalars().all()
    return [McpServerResponse(**s.model_dump()) for s in servers]


@servers_router.delete("/{server_id}", status_code=204)
async def delete_server(
    server_id: uuid.UUID, session: AsyncSession = Depends(get_session)
):
    server = await session.get(McpServer, server_id)
    if not server:
        raise HTTPException(status_code=404, detail="MCP server not found")
    await session.delete(server)
    await session.commit()
