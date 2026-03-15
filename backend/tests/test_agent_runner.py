import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.agent_runner import AgentRunner, AgentResult
from app.services.langfuse_client import LangfuseClient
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
    async def test_sub_agent_limit_reached(self):
        """When max_sub_agents is reached, tool returns limit message."""
        mock = AsyncMock()

        tool_use_response = ClaudeResponse(
            text="",
            input_tokens=10,
            output_tokens=20,
            model="test-model",
            tool_calls=[{
                "id": "t1",
                "name": "spawn_sub_agent",
                "input": {"sub_task": "task1"},
            }],
            messages=[
                {"role": "user", "content": "msg"},
                {"role": "assistant", "content": [
                    {"type": "tool_use", "id": "t1", "name": "spawn_sub_agent", "input": {"sub_task": "task1"}}
                ]},
            ],
        )

        final_response = ClaudeResponse(
            text="done",
            input_tokens=5,
            output_tokens=10,
            model="test-model",
        )

        mock.send_message = AsyncMock(return_value=tool_use_response)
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
            max_sub_agents=0,  # limit is 0
        )

        assert result.output_text == "done"
        # Tool result should contain limit message
        call_kwargs = mock.send_tool_results.call_args.kwargs
        assert "Sub-agent limit reached" in call_kwargs["tool_results"][0]["content"]

    @pytest.mark.asyncio
    async def test_unknown_tool_call(self):
        """When Claude calls an unknown tool, return error message."""
        mock = AsyncMock()

        tool_use_response = ClaudeResponse(
            text="",
            input_tokens=10,
            output_tokens=20,
            model="test-model",
            tool_calls=[{
                "id": "t1",
                "name": "unknown_tool",
                "input": {},
            }],
            messages=[
                {"role": "user", "content": "msg"},
                {"role": "assistant", "content": [
                    {"type": "tool_use", "id": "t1", "name": "unknown_tool", "input": {}}
                ]},
            ],
        )

        final_response = ClaudeResponse(
            text="ok",
            input_tokens=5,
            output_tokens=10,
            model="test-model",
        )

        mock.send_message = AsyncMock(return_value=tool_use_response)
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

        assert result.output_text == "ok"
        call_kwargs = mock.send_tool_results.call_args.kwargs
        assert "Unknown tool" in call_kwargs["tool_results"][0]["content"]

    @pytest.mark.asyncio
    async def test_sub_agent_on_log_called(self):
        """Verify on_log is called during sub-agent spawning."""
        mock = AsyncMock()
        logs: list[str] = []

        async def capture_log(msg: str):
            logs.append(msg)

        tool_use_response = ClaudeResponse(
            text="",
            input_tokens=10,
            output_tokens=20,
            model="test-model",
            tool_calls=[{
                "id": "t1",
                "name": "spawn_sub_agent",
                "input": {"sub_task": "do stuff"},
            }],
            messages=[
                {"role": "user", "content": "msg"},
                {"role": "assistant", "content": [
                    {"type": "tool_use", "id": "t1", "name": "spawn_sub_agent", "input": {"sub_task": "do stuff"}}
                ]},
            ],
        )

        sub_response = ClaudeResponse(
            text="sub done",
            input_tokens=5,
            output_tokens=10,
            model="test-model",
        )

        final_response = ClaudeResponse(
            text="final",
            input_tokens=5,
            output_tokens=10,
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
        await runner.run(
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
            on_log=capture_log,
            can_spawn_sub=True,
            max_sub_agents=2,
        )

        assert any("Spawning sub-agent" in log for log in logs)
        assert any("Sub-agent completed" in log for log in logs)

    @pytest.mark.asyncio
    async def test_tool_results_timeout(self):
        """Timeout during send_tool_results raises TimeoutError."""
        mock = AsyncMock()

        tool_use_response = ClaudeResponse(
            text="",
            input_tokens=10,
            output_tokens=20,
            model="test-model",
            tool_calls=[{
                "id": "t1",
                "name": "spawn_sub_agent",
                "input": {"sub_task": "x"},
            }],
            messages=[
                {"role": "user", "content": "msg"},
                {"role": "assistant", "content": [
                    {"type": "tool_use", "id": "t1", "name": "spawn_sub_agent", "input": {"sub_task": "x"}}
                ]},
            ],
        )

        sub_response = ClaudeResponse(
            text="sub", input_tokens=5, output_tokens=10, model="test-model"
        )

        call_count = 0

        async def fake_send(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return tool_use_response
            return sub_response

        async def slow_tool_results(**kwargs):
            await asyncio.sleep(5)
            return sub_response

        mock.send_message = AsyncMock(side_effect=fake_send)
        mock.send_tool_results = AsyncMock(side_effect=slow_tool_results)

        runner = AgentRunner(claude_client=mock)
        with pytest.raises(TimeoutError, match="timed out"):
            await runner.run(
                system_prompt="sys",
                user_message="msg",
                model="test-model",
                max_tokens=100,
                temperature=0.5,
                timeout_ms=50,
                project_id="p",
                task_id="t",
                run_id="r",
                step_id="s",
                can_spawn_sub=True,
                max_sub_agents=2,
            )

    @pytest.mark.asyncio
    async def test_sub_agent_timeout(self):
        """Sub-agent timeout raises TimeoutError."""
        mock = AsyncMock()

        async def slow_send(**kwargs):
            await asyncio.sleep(5)
            return ClaudeResponse(text="x", input_tokens=1, output_tokens=1, model="m")

        mock.send_message = AsyncMock(side_effect=slow_send)

        runner = AgentRunner(claude_client=mock)
        with pytest.raises(TimeoutError, match="Sub-agent timed out"):
            await runner._run_sub_agent(
                system_prompt="sys",
                user_message="msg",
                model="m",
                max_tokens=100,
                temperature=0.5,
                timeout_ms=50,
            )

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

    @pytest.mark.asyncio
    async def test_langfuse_prompt_used_when_configured(self):
        """When prompt_name is set and Langfuse returns a prompt, it overrides system_prompt."""
        client = _make_mock_client("result")
        mock_langfuse = MagicMock(spec=LangfuseClient)
        mock_langfuse.fetch_prompt.return_value = {
            "text": "Langfuse prompt text",
            "version": 5,
        }

        runner = AgentRunner(claude_client=client, langfuse_client=mock_langfuse)
        result = await runner.run(
            system_prompt="original prompt",
            user_message="msg",
            model="test-model",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
            prompt_name="my-prompt",
            prompt_label="prod",
        )

        mock_langfuse.fetch_prompt.assert_called_once_with("my-prompt", label="prod")
        # Verify the Langfuse prompt was used (check the system_prompt in the call)
        call_kwargs = client.send_message.call_args.kwargs
        assert call_kwargs["system_prompt"] == "Langfuse prompt text"
        assert result.output_text == "result"

    @pytest.mark.asyncio
    async def test_auto_model_routing_log(self):
        """When model is 'auto', the log message includes routing reason."""
        client = _make_mock_client("text")
        runner = AgentRunner(claude_client=client)
        logs: list[str] = []

        async def capture_log(msg: str):
            logs.append(msg)

        await runner.run(
            system_prompt="sys",
            user_message="Hello",  # short = simple_prompt -> haiku
            model="auto",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
            on_log=capture_log,
        )

        assert any("auto: simple_prompt" in log for log in logs)
        assert any("haiku" in log for log in logs)

    @pytest.mark.asyncio
    async def test_routing_decision_included_for_auto_model(self):
        """AgentResult includes routing_decision when model is auto."""
        client = _make_mock_client("text")
        runner = AgentRunner(claude_client=client)
        result = await runner.run(
            system_prompt="sys",
            user_message="Hello",
            model="auto",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
        )
        assert result.routing_decision is not None
        assert result.routing_decision.model == "claude-haiku-4-5"

    @pytest.mark.asyncio
    async def test_routing_decision_none_for_explicit_model(self):
        """AgentResult has no routing_decision when model is explicit."""
        client = _make_mock_client("text")
        runner = AgentRunner(claude_client=client)
        result = await runner.run(
            system_prompt="sys",
            user_message="Hello",
            model="test-model",
            max_tokens=100,
            temperature=0.5,
            timeout_ms=5000,
            project_id="p",
            task_id="t",
            run_id="r",
            step_id="s",
        )
        assert result.routing_decision is None
