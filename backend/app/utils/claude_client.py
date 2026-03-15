import asyncio
import json
import shutil
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ClaudeResponse:
    text: str
    input_tokens: int
    output_tokens: int
    model: str
    tool_calls: list[dict[str, Any]] | None = None
    messages: list[dict[str, Any]] | None = None


class ClaudeClient:
    """Calls Claude via the `claude` CLI subprocess (uses setup-token auth)."""

    def __init__(self) -> None:
        self._claude_path = shutil.which("claude")
        if not self._claude_path:
            raise ValueError(
                "claude CLI not found in PATH. "
                "Install Claude Code and run `claude setup-token`."
            )

    async def send_message(
        self,
        system_prompt: str,
        user_message: str,
        model: str = "claude-sonnet-4-6",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        tools: list[dict] | None = None,
    ) -> ClaudeResponse:
        prompt = f"{system_prompt}\n\n{user_message}"

        cmd = [
            self._claude_path,
            "-p", prompt,
            "--model", model,
            "--output-format", "json",
        ]

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            error_msg = stderr.decode().strip() or "claude CLI failed"
            raise RuntimeError(f"claude CLI error (exit {proc.returncode}): {error_msg}")

        data = json.loads(stdout.decode())
        return self._parse_cli_response(data, model)

    async def send_tool_results(
        self,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tool_results: list[dict[str, Any]],
        model: str = "claude-sonnet-4-6",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        tools: list[dict] | None = None,
    ) -> ClaudeResponse:
        # Build a single prompt combining conversation history + tool results
        parts = [system_prompt]
        for msg in messages:
            content = msg.get("content", "")
            if isinstance(content, str):
                parts.append(content)
            elif isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        parts.append(block["text"])

        for tr in tool_results:
            parts.append(f"Tool result: {tr['content']}")

        prompt = "\n\n".join(parts)
        return await self.send_message(
            system_prompt="",
            user_message=prompt,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            tools=tools,
        )

    def _parse_cli_response(
        self, data: dict[str, Any], model: str
    ) -> ClaudeResponse:
        result_text = data.get("result", "")
        usage = data.get("usage", {})
        input_tokens = usage.get("input_tokens", 0)
        output_tokens = usage.get("output_tokens", 0)
        actual_model = model

        # Extract model from modelUsage if available
        model_usage = data.get("modelUsage", {})
        if model_usage:
            actual_model = next(iter(model_usage.keys()), model)

        return ClaudeResponse(
            text=result_text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            model=actual_model,
            messages=[
                {"role": "user", "content": "prompt"},
                {"role": "assistant", "content": [{"type": "text", "text": result_text}]},
            ],
        )
