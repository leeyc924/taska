import asyncio
import json
import time
import uuid
from dataclasses import dataclass
from typing import Awaitable, Callable

from app.services.langfuse_client import LangfuseClient
from app.services.model_router import ModelRouter, RoutingDecision
from app.utils.claude_client import ClaudeClient, ClaudeResponse
from app.utils.file_store import FileStore


SPAWN_SUB_AGENT_TOOL = {
    "name": "spawn_sub_agent",
    "description": (
        "Spawn a sub-agent to handle a specific sub-task. "
        "The sub-agent runs with the given system prompt and task description."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "sub_task": {
                "type": "string",
                "description": "Description of the sub-task for the sub-agent",
            },
            "system_prompt": {
                "type": "string",
                "description": "System prompt for the sub-agent",
            },
        },
        "required": ["sub_task"],
    },
}


@dataclass(frozen=True)
class AgentResult:
    output_text: str
    summary: str
    artifacts: list[str]
    input_tokens: int
    output_tokens: int
    duration_ms: int
    model: str
    routing_decision: RoutingDecision | None = None
    sub_agent_results: list["AgentResult"] = ()  # type: ignore[assignment]


class AgentRunner:
    """Runs a single agent as an isolated asyncio task."""

    def __init__(
        self,
        claude_client: ClaudeClient | None = None,
        file_store: FileStore | None = None,
        model_router: ModelRouter | None = None,
        langfuse_client: LangfuseClient | None = None,
    ) -> None:
        self.claude_client = claude_client or ClaudeClient()
        self.file_store = file_store or FileStore()
        self.model_router = model_router or ModelRouter()
        self.langfuse = langfuse_client or LangfuseClient()

    @staticmethod
    def build_sub_agent_prompt(sub_agent_configs: list[dict]) -> str:
        if not sub_agent_configs:
            return ""

        lines = [
            "\n## Available SubAgents\n",
            "You can dispatch the following subagents using the Agent tool:\n",
        ]
        conditions = []
        for cfg in sub_agent_configs:
            name = cfg["name"]
            desc = cfg.get("description", "")
            max_c = cfg["max_calls"]
            timeout = cfg["timeout_seconds"]
            lines.append(
                f"- **{name}** (max {max_c} calls, timeout {timeout}s): {desc}"
            )
            if cfg.get("condition"):
                conditions.append(
                    f'Condition for "{name}": "{cfg["condition"]}"'
                )

        if conditions:
            lines.append("")
            lines.extend(conditions)

        return "\n".join(lines)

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
        can_spawn_sub: bool = False,
        max_sub_agents: int = 0,
        prompt_name: str | None = None,
        prompt_label: str | None = None,
        registered_sub_agents: list[dict] | None = None,
        sub_agent_execution_mode: str = "autonomous",
    ) -> AgentResult:
        start = time.monotonic()

        # Resolve prompt: prefer Langfuse versioned prompt, fall back to system_prompt
        resolved_prompt = system_prompt
        if prompt_name:
            fetched = self.langfuse.fetch_prompt(prompt_name, label=prompt_label)
            if fetched:
                resolved_prompt = fetched["text"]

        routing = self.model_router.route(user_message, model=model)
        resolved_model = routing.model

        if on_log:
            label = f"Agent started -- model: {resolved_model}"
            if routing.reason != "explicit_model":
                label += f" (auto: {routing.reason})"
            await on_log(label)

        # Run registered sub-agents (sequential/parallel)
        sub_results_text = ""
        if registered_sub_agents and sub_agent_execution_mode in ("sequential", "parallel"):
            sub_results_text = await self._run_registered_sub_agents(
                registered_sub_agents, sub_agent_execution_mode,
                project_id=project_id, task_id=task_id,
                run_id=run_id, step_id=step_id, on_log=on_log,
            )
            resolved_prompt = resolved_prompt + "\n" + sub_results_text

        # Inject autonomous sub-agent info into prompt
        if registered_sub_agents and sub_agent_execution_mode == "autonomous":
            sub_configs = [
                {
                    "name": sa["name"],
                    "description": sa.get("description", ""),
                    "max_calls": sa["max_calls"],
                    "timeout_seconds": sa["timeout_seconds"],
                    "condition": sa.get("condition"),
                }
                for sa in registered_sub_agents
            ]
            resolved_prompt = resolved_prompt + self.build_sub_agent_prompt(sub_configs)

        tools = [SPAWN_SUB_AGENT_TOOL] if can_spawn_sub else None
        sub_agent_results: list[AgentResult] = []
        total_input_tokens = 0
        total_output_tokens = 0
        spawned_count = 0

        try:
            response = await asyncio.wait_for(
                self.claude_client.send_message(
                    system_prompt=resolved_prompt,
                    user_message=user_message,
                    model=resolved_model,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    tools=tools,
                ),
                timeout=timeout_ms / 1000,
            )
        except asyncio.TimeoutError:
            duration_ms = int((time.monotonic() - start) * 1000)
            raise TimeoutError(
                f"Agent timed out after {duration_ms}ms"
            ) from None

        total_input_tokens += response.input_tokens
        total_output_tokens += response.output_tokens

        # Handle tool_use responses for sub-agent spawning
        while response.tool_calls and can_spawn_sub:
            tool_results = []
            for tool_call in response.tool_calls:
                if (
                    tool_call["name"] == "spawn_sub_agent"
                    and spawned_count < max_sub_agents
                ):
                    spawned_count += 1
                    tool_input = tool_call["input"]
                    sub_task = tool_input.get("sub_task", "")
                    sub_prompt = tool_input.get(
                        "system_prompt",
                        "You are a helpful sub-agent. Complete the given task.",
                    )

                    if on_log:
                        await on_log(
                            f"Spawning sub-agent #{spawned_count}: {sub_task[:80]}"
                        )

                    sub_result = await self._run_sub_agent(
                        system_prompt=sub_prompt,
                        user_message=sub_task,
                        model=resolved_model,
                        max_tokens=max_tokens,
                        temperature=temperature,
                        timeout_ms=timeout_ms,
                        on_log=on_log,
                    )
                    sub_agent_results.append(sub_result)
                    total_input_tokens += sub_result.input_tokens
                    total_output_tokens += sub_result.output_tokens

                    tool_results.append({
                        "tool_use_id": tool_call["id"],
                        "content": sub_result.output_text[:2000],
                    })
                elif (
                    tool_call["name"] == "spawn_sub_agent"
                    and spawned_count >= max_sub_agents
                ):
                    tool_results.append({
                        "tool_use_id": tool_call["id"],
                        "content": f"Sub-agent limit reached ({max_sub_agents}). Cannot spawn more.",
                    })
                else:
                    tool_results.append({
                        "tool_use_id": tool_call["id"],
                        "content": f"Unknown tool: {tool_call['name']}",
                    })

            # Send tool results back to continue the conversation
            try:
                response = await asyncio.wait_for(
                    self.claude_client.send_tool_results(
                        system_prompt=resolved_prompt,
                        messages=response.messages,
                        tool_results=tool_results,
                        model=resolved_model,
                        max_tokens=max_tokens,
                        temperature=temperature,
                        tools=tools,
                    ),
                    timeout=timeout_ms / 1000,
                )
            except asyncio.TimeoutError:
                duration_ms = int((time.monotonic() - start) * 1000)
                raise TimeoutError(
                    f"Agent timed out after {duration_ms}ms"
                ) from None

            total_input_tokens += response.input_tokens
            total_output_tokens += response.output_tokens

        duration_ms = int((time.monotonic() - start) * 1000)

        if on_log:
            total_tokens = total_input_tokens + total_output_tokens
            await on_log(
                f"Agent completed -- {total_tokens} tokens, {duration_ms}ms"
            )

        summary = response.text[:200] + ("..." if len(response.text) > 200 else "")

        return AgentResult(
            output_text=response.text,
            summary=summary,
            artifacts=[],
            input_tokens=total_input_tokens,
            output_tokens=total_output_tokens,
            duration_ms=duration_ms,
            model=response.model,
            routing_decision=routing if routing.reason != "explicit_model" else None,
            sub_agent_results=sub_agent_results,
        )

    async def _run_registered_sub_agents(
        self,
        sub_agents: list[dict],
        mode: str,
        **kwargs,
    ) -> str:
        results = []

        async def run_one(sa: dict) -> str:
            try:
                result = await asyncio.wait_for(
                    self._run_sub_agent(
                        system_prompt=sa["system_prompt"],
                        user_message=sa.get("task", "Execute your role."),
                        model=sa["model"],
                        max_tokens=sa.get("max_tokens", 4096),
                        temperature=sa.get("temperature", 0.7),
                        timeout_ms=sa["timeout_seconds"] * 1000,
                        on_log=kwargs.get("on_log"),
                    ),
                    timeout=sa["timeout_seconds"],
                )
                output = result.output_text[:2000]
                return f"### {sa['name']} [SUCCESS]\n{output}"
            except asyncio.TimeoutError:
                return f"### {sa['name']} [FAILED]\nError: Timeout after {sa['timeout_seconds']}s"
            except Exception as e:
                return f"### {sa['name']} [FAILED]\nError: {str(e)[:500]}"

        if mode == "sequential":
            for sa in sorted(sub_agents, key=lambda x: x.get("priority", 0)):
                results.append(await run_one(sa))
        else:  # parallel
            tasks = [run_one(sa) for sa in sub_agents]
            results = list(await asyncio.gather(*tasks))

        return "## SubAgent Results\n\n" + "\n\n".join(results)

    async def _run_sub_agent(
        self,
        system_prompt: str,
        user_message: str,
        model: str,
        max_tokens: int,
        temperature: float,
        timeout_ms: int,
        on_log: Callable[[str], Awaitable[None]] | None = None,
    ) -> AgentResult:
        """Run a sub-agent without further sub-spawning."""
        start = time.monotonic()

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
                f"Sub-agent timed out after {duration_ms}ms"
            ) from None

        duration_ms = int((time.monotonic() - start) * 1000)

        if on_log:
            await on_log(
                f"Sub-agent completed -- "
                f"{response.input_tokens + response.output_tokens} tokens, "
                f"{duration_ms}ms"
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
