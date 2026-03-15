from dataclasses import dataclass
from typing import Any

from anthropic import AsyncAnthropic

from app.config import settings


@dataclass(frozen=True)
class ClaudeResponse:
    text: str
    input_tokens: int
    output_tokens: int
    model: str
    tool_calls: list[dict[str, Any]] | None = None
    messages: list[dict[str, Any]] | None = None


class ClaudeClient:
    def __init__(self) -> None:
        if settings.anthropic_auth_token:
            self._client = AsyncAnthropic(auth_token=settings.anthropic_auth_token)
        elif settings.anthropic_api_key:
            self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        else:
            raise ValueError(
                "No Anthropic auth configured. "
                "Set ANTHROPIC_AUTH_TOKEN or ANTHROPIC_API_KEY in .env"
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
        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_message}],
        }
        if tools:
            kwargs["tools"] = tools

        response = await self._client.messages.create(**kwargs)
        return self._parse_response(
            response,
            model,
            messages=[{"role": "user", "content": user_message}],
        )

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
        # Build tool_result content blocks
        result_content = [
            {
                "type": "tool_result",
                "tool_use_id": tr["tool_use_id"],
                "content": tr["content"],
            }
            for tr in tool_results
        ]

        updated_messages = [
            *messages,
            {"role": "user", "content": result_content},
        ]

        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system_prompt,
            "messages": updated_messages,
        }
        if tools:
            kwargs["tools"] = tools

        response = await self._client.messages.create(**kwargs)
        return self._parse_response(response, model, messages=updated_messages)

    def _parse_response(
        self,
        response: Any,
        model: str,
        messages: list[dict[str, Any]],
    ) -> ClaudeResponse:
        text = ""
        tool_calls: list[dict[str, Any]] = []

        for block in response.content:
            if block.type == "text":
                text += block.text
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "input": block.input,
                })

        # Build the full message history including assistant response
        assistant_content = []
        for block in response.content:
            if block.type == "text":
                assistant_content.append({"type": "text", "text": block.text})
            elif block.type == "tool_use":
                assistant_content.append({
                    "type": "tool_use",
                    "id": block.id,
                    "name": block.name,
                    "input": block.input,
                })

        full_messages = [
            *messages,
            {"role": "assistant", "content": assistant_content},
        ]

        return ClaudeResponse(
            text=text,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            model=model,
            tool_calls=tool_calls if tool_calls else None,
            messages=full_messages,
        )
