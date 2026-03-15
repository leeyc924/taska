import json
import time
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel

from app.utils.claude_client import ClaudeClient

router = APIRouter(prefix="/api/settings", tags=["settings"])

SETTINGS_PATH = Path("settings.json")
DEFAULTS = {
    "langfuse_host": "http://localhost:3000",
    "langfuse_public_key": "",
    "langfuse_secret_key": "",
    "artifact_base_path": "./artifacts",
    "default_model": "claude-sonnet-4-6",
}


class SettingsUpdate(BaseModel):
    langfuse_host: str | None = None
    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None
    artifact_base_path: str | None = None
    default_model: str | None = None


def _read() -> dict:
    if SETTINGS_PATH.exists():
        return json.loads(SETTINGS_PATH.read_text())
    return {**DEFAULTS}


def _write(data: dict) -> None:
    SETTINGS_PATH.write_text(json.dumps(data, indent=2))


@router.get("")
async def get_settings():
    return _read()


@router.patch("")
async def update_settings(body: SettingsUpdate):
    current = _read()
    updates = body.model_dump(exclude_unset=True)
    merged = {**current, **updates}
    _write(merged)
    return merged


@router.post("/test-connection")
async def test_connection():
    try:
        client = ClaudeClient()
    except ValueError as e:
        return {"success": False, "error": str(e)}

    try:
        start = time.monotonic()
        result = await client.send_message(
            system_prompt="Respond with just 'ok'.",
            user_message="Hello",
            model="claude-haiku-4-5",
            max_tokens=16,
            temperature=0.0,
        )
        latency_ms = int((time.monotonic() - start) * 1000)
        return {
            "success": True,
            "model": result.model,
            "latency_ms": latency_ms,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
