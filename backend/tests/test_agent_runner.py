import asyncio
from unittest.mock import AsyncMock

import pytest

from app.services.agent_runner import AgentRunner, AgentResult
from app.utils.claude_client import ClaudeResponse


def _make_mock_client(text: str = "Hello world", delay: float = 0.0):
    """Create a mock ClaudeClient returning a fixed response."""
    mock = AsyncMock()
    response = ClaudeResponse(
        text=text, input_tokens=10, output_tokens=20, model="test-model"
    )

    async def fake_send(**kwargs):
        if delay > 0:
            await asyncio.sleep(delay)
        return response

    mock.send_message = AsyncMock(side_effect=fake_send)
    return mock


class TestAgentRunnerRun:
    @pytest.mark.asyncio
    async def test_returns_agent_result(self):
        client = _make_mock_client("result text")
        runner = AgentRunner(claude_client=client)
        result = await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="test-model",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
        )
        assert isinstance(result, AgentResult)
        assert result.output_text == "result text"
        assert result.input_tokens == 10
        assert result.output_tokens == 20
        assert result.model == "test-model"
        assert result.duration_ms >= 0

    @pytest.mark.asyncio
    async def test_summary_truncated_at_200(self):
        long_text = "a" * 300
        client = _make_mock_client(long_text)
        runner = AgentRunner(claude_client=client)
        result = await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="m",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
        )
        assert len(result.summary) == 203  # 200 + "..."
        assert result.summary.endswith("...")

    @pytest.mark.asyncio
    async def test_summary_not_truncated_when_short(self):
        client = _make_mock_client("short")
        runner = AgentRunner(claude_client=client)
        result = await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="m",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
        )
        assert result.summary == "short"

    @pytest.mark.asyncio
    async def test_timeout_raises(self):
        client = _make_mock_client("x", delay=2.0)
        runner = AgentRunner(claude_client=client)
        with pytest.raises(TimeoutError, match="timed out"):
            await runner.run(
                system_prompt="sys",
                user_message="msg",
                model="m",
                max_tokens=100,
                temperature=0.5,
                timeout_ms=50,  # 50ms timeout
                project_id="p",
                task_id="t",
                run_id="r",
                step_id="s",
            )

    @pytest.mark.asyncio
    async def test_on_log_called(self):
        client = _make_mock_client("text")
        runner = AgentRunner(claude_client=client)
        logs: list[str] = []

        async def capture_log(msg: str):
            logs.append(msg)

        await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="my-model",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
            on_log=capture_log,
        )
        assert len(logs) == 2
        assert "started" in logs[0]
        assert "completed" in logs[1]

    @pytest.mark.asyncio
    async def test_sub_agent_spawning(self):
        """When can_spawn_sub=True and Claude returns a tool_use, a sub-agent runs."""
        mock = AsyncMock()

        # First response: tool_use for spawn_sub_agent
        tool_use_response = ClaudeResponse(
            text="",
            input_tokens=10,
            output_tokens=20,
            model="test-model",
            tool_calls=[{
                "id": "tool_1",
                "name": "spawn_sub_agent",
                "input": {"sub_task": "do something"},
            }],
            messages=[
                {"role": "user", "content": "msg"},
                {"role": "assistant", "content": [
                    {"type": "tool_use", "id": "tool_1", "name": "spawn_sub_agent", "input": {"sub_task": "do something"}}
                ]},
            ],
        )

        # Sub-agent response (via send_message for the sub-agent)
        sub_response = ClaudeResponse(
            text="sub result",
            input_tokens=5,
            output_tokens=10,
            model="test-model",
        )

        # Final response after tool_result
        final_response = ClaudeResponse(
            text="final answer",
            input_tokens=15,
            output_tokens=25,
            model="test-model",
        )

        call_count = 0

        async def fake_send(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return tool_use_response
            return sub_response

        mock.send_message = AsyncMock(side_effect=fake_send)
        mock.send_tool_results = AsyncMock(return_value=final_response)

        runner = AgentRunner(claude_client=mock)
        result = await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="test-model",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
            can_spawn_sub=True,
            max_sub_agents=2,
        )

        assert result.output_text == "final answer"
        assert len(result.sub_agent_results) == 1
        assert result.sub_agent_results[0].output_text == "sub result"
        # Tokens should include all calls
        assert result.input_tokens == 10 + 5 + 15  # main + sub + final
        assert result.output_tokens == 20 + 10 + 25

    @pytest.mark.asyncio
    async def test_artifacts_empty_by_default(self):
        client = _make_mock_client("x")
        runner = AgentRunner(claude_client=client)
        result = await runner.run(
            system_prompt="sys",
            user_message="msg",
            model="m",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
        )
        assert result.artifacts == []
