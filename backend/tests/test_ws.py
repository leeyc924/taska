import pytest
from httpx import ASGITransport, AsyncClient
from starlette.testclient import TestClient
from app.main import app


def test_websocket_connect():
    client = TestClient(app)
    with client.websocket_connect("/ws/workflow-runs/00000000-0000-0000-0000-000000000001") as ws:
        # Just verify connection works
        pass
