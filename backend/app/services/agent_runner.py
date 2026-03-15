import asyncio
import time
from dataclasses import dataclass
from typing import Awaitable, Callable

from app.utils.claude_client import ClaudeClient
from app.utils.file_store import FileStore


@dataclass(frozen=True)
class AgentResult:
    output_text: str
    summary: str
    artifacts: list[str]
    input_tokens: int
    output_tokens: int
    duration_ms: int
    model: str


class AgentRunner:
    """Runs a single agent as an isolated asyncio task."""

    def __init__(
        self,
        claude_client: ClaudeClient | None = None,
        file_store: FileStore | None = None,
    ) -> None:
        self.claude_client = claude_client or ClaudeClient()
        self.file_store = file_store or FileStore()

    async def run(
        self,
        system_prompt: str,
        user_message: str,
        model: str,
        max_tokens: int,
        temperature: float,
        timeout_ms: int,
        project_id: str,
        task_id: str,
        run_id: str,
        step_id: str,
        on_log: Callable[[str], Awaitable[None]] | None = None,
    ) -> AgentResult:
        start = time.monotonic()

        if on_log:
            await on_log(f"Agent started -- model: {model}")

        try:
            response = await asyncio.wait_for(
                self.claude_client.send_message(
                    system_prompt=system_prompt,
                    user_message=user_message,
                    model=model,
                    max_tokens=max_tokens,
                    temperature=temperature,
                ),
                timeout=timeout_ms / 1000,
            )
        except asyncio.TimeoutError:
            duration_ms = int((time.monotonic() - start) * 1000)
            raise TimeoutError(
                f"Agent timed out after {duration_ms}ms"
            ) from None

        duration_ms = int((time.monotonic() - start) * 1000)

        if on_log:
            total_tokens = response.input_tokens + response.output_tokens
            await on_log(
                f"Agent completed -- {total_tokens} tokens, {duration_ms}ms"
            )

        summary = response.text[:200] + ("..." if len(response.text) > 200 else "")

        return AgentResult(
            output_text=response.text,
            summary=summary,
            artifacts=[],
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            duration_ms=duration_ms,
            model=response.model,
        )
