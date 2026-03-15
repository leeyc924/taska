import copy

from app.services.context_manager import ContextManager


class TestPostMessageAddsToContext:
    def test_post_message_adds_to_context(self):
        ctx = ContextManager.initialize("task")
        new_ctx = ContextManager.post_message(ctx, "step-1", "step-2", "info", "hello")
        assert len(new_ctx["messages"]) == 1
        msg = new_ctx["messages"][0]
        assert msg["from"] == "step-1"
        assert msg["to"] == "step-2"
        assert msg["type"] == "info"
        assert msg["content"] == "hello"


class TestPostMessageIsImmutable:
    def test_post_message_is_immutable(self):
        ctx = ContextManager.initialize("task")
        original = copy.deepcopy(ctx)
        ContextManager.post_message(ctx, "a", "b", "info", "x")
        assert ctx == original


class TestGetMessagesForFiltersCorrectly:
    def test_get_messages_for_filters_correctly(self):
        ctx = ContextManager.initialize("task")
        ctx = ContextManager.post_message(ctx, "s1", "s2", "info", "for s2")
        ctx = ContextManager.post_message(ctx, "s1", "s3", "info", "for s3")
        ctx = ContextManager.post_message(ctx, "s2", "s2", "data", "also s2")
        msgs = ContextManager.get_messages_for(ctx, "s2")
        assert len(msgs) == 2
        assert msgs[0]["content"] == "for s2"
        assert msgs[1]["content"] == "also s2"


class TestGetMessagesForEmpty:
    def test_get_messages_for_empty(self):
        ctx = ContextManager.initialize("task")
        msgs = ContextManager.get_messages_for(ctx, "nonexistent")
        assert msgs == []

    def test_get_messages_for_empty_no_messages_key(self):
        msgs = ContextManager.get_messages_for({}, "any")
        assert msgs == []
