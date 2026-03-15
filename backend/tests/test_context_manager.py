import copy

import pytest

from app.services.context_manager import ContextManager


class TestInitialize:
    def test_returns_expected_structure(self):
        ctx = ContextManager.initialize("Do something")
        assert ctx["task_input"] == "Do something"
        assert ctx["step_results"] == {}
        assert ctx["shared_data"] == {}
        assert ctx["injected"] == []
        assert ctx["messages"] == []

    def test_empty_input(self):
        ctx = ContextManager.initialize("")
        assert ctx["task_input"] == ""


class TestAppendStepResult:
    def test_adds_step_result(self):
        ctx = ContextManager.initialize("task")
        new_ctx = ContextManager.append_step_result(ctx, "step-1", "done", ["a.txt"])
        assert new_ctx["step_results"]["step-1"] == {
            "summary": "done",
            "artifacts": ["a.txt"],
        }

    def test_preserves_existing_step_results(self):
        ctx = ContextManager.initialize("task")
        ctx1 = ContextManager.append_step_result(ctx, "step-1", "s1", [])
        ctx2 = ContextManager.append_step_result(ctx1, "step-2", "s2", ["b.txt"])
        assert "step-1" in ctx2["step_results"]
        assert "step-2" in ctx2["step_results"]

    def test_immutability(self):
        ctx = ContextManager.initialize("task")
        original = copy.deepcopy(ctx)
        ContextManager.append_step_result(ctx, "step-1", "done", [])
        assert ctx == original


class TestInjectMessage:
    def test_adds_injection(self):
        ctx = ContextManager.initialize("task")
        new_ctx = ContextManager.inject_message(ctx, "please hurry", "step-2")
        assert len(new_ctx["injected"]) == 1
        assert new_ctx["injected"][0]["message"] == "please hurry"
        assert new_ctx["injected"][0]["at_step"] == "step-2"
        assert "timestamp" in new_ctx["injected"][0]

    def test_immutability(self):
        ctx = ContextManager.initialize("task")
        original = copy.deepcopy(ctx)
        ContextManager.inject_message(ctx, "msg", "step-1")
        assert ctx == original


class TestPostMessage:
    def test_adds_message(self):
        ctx = ContextManager.initialize("task")
        new_ctx = ContextManager.post_message(ctx, "step-1", "step-2", "info", "hello")
        assert len(new_ctx["messages"]) == 1
        msg = new_ctx["messages"][0]
        assert msg == {
            "from": "step-1",
            "to": "step-2",
            "type": "info",
            "content": "hello",
        }

    def test_immutability(self):
        ctx = ContextManager.initialize("task")
        original = copy.deepcopy(ctx)
        ContextManager.post_message(ctx, "a", "b", "info", "x")
        assert ctx == original


class TestGetMessagesFor:
    def test_returns_matching_messages(self):
        ctx = ContextManager.initialize("task")
        ctx = ContextManager.post_message(ctx, "s1", "s2", "info", "for s2")
        ctx = ContextManager.post_message(ctx, "s1", "s3", "info", "for s3")
        ctx = ContextManager.post_message(ctx, "s2", "s2", "info", "also s2")
        msgs = ContextManager.get_messages_for(ctx, "s2")
        assert len(msgs) == 2
        assert msgs[0]["content"] == "for s2"
        assert msgs[1]["content"] == "also s2"

    def test_wildcard_messages(self):
        ctx = ContextManager.initialize("task")
        ctx = ContextManager.post_message(ctx, "s1", "*", "broadcast", "all")
        msgs = ContextManager.get_messages_for(ctx, "any-step")
        assert len(msgs) == 1
        assert msgs[0]["content"] == "all"

    def test_no_matches(self):
        ctx = ContextManager.initialize("task")
        ctx = ContextManager.post_message(ctx, "s1", "s2", "info", "x")
        msgs = ContextManager.get_messages_for(ctx, "s3")
        assert msgs == []
