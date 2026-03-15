"""Tests for app.database to cover init_db and get_session."""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import init_db, get_session


@pytest.mark.asyncio
async def test_init_db():
    """init_db should call create_all on the metadata."""
    mock_conn = MagicMock()
    mock_conn.run_sync = AsyncMock()

    mock_context = AsyncMock()
    mock_context.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_context.__aexit__ = AsyncMock(return_value=False)

    with patch("app.database.engine") as mock_engine:
        mock_engine.begin.return_value = mock_context
        await init_db()
        mock_conn.run_sync.assert_called_once()


@pytest.mark.asyncio
async def test_get_session_yields_session():
    """get_session should yield an AsyncSession."""
    mock_session = AsyncMock(spec=AsyncSession)

    mock_context = AsyncMock()
    mock_context.__aenter__ = AsyncMock(return_value=mock_session)
    mock_context.__aexit__ = AsyncMock(return_value=False)

    with patch("app.database.async_session", return_value=mock_context):
        gen = get_session()
        session = await gen.__anext__()
        assert session is mock_session
        with pytest.raises(StopAsyncIteration):
            await gen.__anext__()
