"""Tests for the settings API."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def settings_file(tmp_path: Path):
    path = tmp_path / "settings.json"
    with patch("app.routers.settings.SETTINGS_PATH", path):
        yield path


@pytest.fixture
async def client(settings_file):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_get_settings_returns_defaults(client, settings_file):
    resp = await client.get("/api/settings")
    assert resp.status_code == 200
    data = resp.json()
    assert data["default_model"] == "claude-sonnet-4-6"
    assert data["artifact_base_path"] == "./artifacts"
    assert data["langfuse_host"] == "http://localhost:3000"


async def test_patch_settings_updates_values(client, settings_file):
    resp = await client.patch(
        "/api/settings",
        json={"default_model": "claude-haiku-4-5"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["default_model"] == "claude-haiku-4-5"
    # Other defaults preserved
    assert data["artifact_base_path"] == "./artifacts"

    # Verify persisted
    stored = json.loads(settings_file.read_text())
    assert stored["default_model"] == "claude-haiku-4-5"


async def test_patch_preserves_existing_values(client, settings_file):
    # First patch
    await client.patch("/api/settings", json={"default_model": "custom-model"})
    # Second patch different field
    resp = await client.patch(
        "/api/settings", json={"artifact_base_path": "/tmp/artifacts"}
    )
    data = resp.json()
    assert data["default_model"] == "custom-model"
    assert data["artifact_base_path"] == "/tmp/artifacts"
