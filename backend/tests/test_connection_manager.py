"""Tests for ConnectionManager broadcast with dead socket cleanup."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.services.connection_manager import ConnectionManager


class TestConnectionManagerBroadcast:
    @pytest.mark.asyncio
    async def test_broadcast_sends_to_all(self):
        mgr = ConnectionManager()
        ws1 = AsyncMock()
        ws2 = AsyncMock()
        ws1.accept = AsyncMock()
        ws2.accept = AsyncMock()

        await mgr.connect("run-1", ws1)
        await mgr.connect("run-1", ws2)

        await mgr.broadcast("run-1", {"event": "test"})

        ws1.send_json.assert_called_once_with({"event": "test"})
        ws2.send_json.assert_called_once_with({"event": "test"})

    @pytest.mark.asyncio
    async def test_broadcast_no_connections(self):
        mgr = ConnectionManager()
        # Should not raise
        await mgr.broadcast("nonexistent", {"event": "test"})

    @pytest.mark.asyncio
    async def test_broadcast_removes_dead_sockets(self):
        mgr = ConnectionManager()
        ws_good = AsyncMock()
        ws_good.accept = AsyncMock()
        ws_dead = AsyncMock()
        ws_dead.accept = AsyncMock()
        ws_dead.send_json = AsyncMock(side_effect=RuntimeError("connection closed"))

        await mgr.connect("run-1", ws_good)
        await mgr.connect("run-1", ws_dead)

        await mgr.broadcast("run-1", {"event": "update"})

        ws_good.send_json.assert_called_once_with({"event": "update"})
        # Dead socket should be removed
        assert ws_dead not in mgr._connections["run-1"]
        assert ws_good in mgr._connections["run-1"]
