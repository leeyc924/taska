from typing import Any
from datetime import datetime, timezone


class ContextManager:
    """Manages the shared workflow context (immutable pattern -- returns new dicts)."""

    @staticmethod
    def initialize(task_input: str) -> dict[str, Any]:
        return {
            "task_input": task_input,
            "step_results": {},
            "shared_data": {},
            "injected": [],
            "messages": [],
        }

    @staticmethod
    def append_step_result(
        context: dict[str, Any],
        step_id: str,
        summary: str,
        artifacts: list[str],
    ) -> dict[str, Any]:
        new_context = {**context}
        new_context["step_results"] = {
            **context.get("step_results", {}),
            step_id: {"summary": summary, "artifacts": artifacts},
        }
        return new_context

    @staticmethod
    def inject_message(
        context: dict[str, Any], message: str, at_step: str
    ) -> dict[str, Any]:
        new_context = {**context}
        new_context["injected"] = [
            *context.get("injected", []),
            {
                "message": message,
                "at_step": at_step,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        ]
        return new_context

    @staticmethod
    def post_message(
        context: dict[str, Any],
        from_step: str,
        to_step: str,
        msg_type: str,
        content: str,
    ) -> dict[str, Any]:
        new_context = {**context}
        new_context["messages"] = [
            *context.get("messages", []),
            {"from": from_step, "to": to_step, "type": msg_type, "content": content},
        ]
        return new_context

    @staticmethod
    def get_messages_for(context: dict[str, Any], step_id: str) -> list[dict]:
        return [
            m
            for m in context.get("messages", [])
            if m.get("to") == step_id or m.get("to") == "*"
        ]
