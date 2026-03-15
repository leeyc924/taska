"""Tests for app.main lifespan and health endpoint."""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from httpx import ASGITransport, AsyncClient

from app.main import app, lifespan


@pytest.mark.asyncio
async def test_health_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_lifespan_creates_artifacts_dir_and_inits_db():
    """Lifespan should create artifact dir and initialize database."""
    mock_path = MagicMock()
    mock_app = MagicMock()

    with patch("app.main.settings") as mock_settings, \
         patch("app.main.init_db", new_callable=AsyncMock) as mock_init_db:
        mock_settings.artifact_base_path = mock_path

        async with lifespan(mock_app):
            pass

        mock_path.mkdir.assert_called_once_with(parents=True, exist_ok=True)
        mock_init_db.assert_awaited_once()
