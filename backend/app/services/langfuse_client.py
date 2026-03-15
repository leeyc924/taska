from __future__ import annotations

from langfuse import Langfuse

from app.config import settings


class LangfuseClient:
    """Wraps Langfuse SDK. No-ops gracefully when not configured."""

    def __init__(self) -> None:
        self._client: Langfuse | None = None
        if settings.langfuse_public_key and settings.langfuse_secret_key:
            self._client = Langfuse(
                public_key=settings.langfuse_public_key,
                secret_key=settings.langfuse_secret_key,
                host=settings.langfuse_host,
            )

    @property
    def enabled(self) -> bool:
        return self._client is not None

    def create_trace(self, workflow_run_id: str, task_title: str) -> str | None:
        if not self._client:
            return None
        trace = self._client.trace(id=workflow_run_id, name=task_title)
        return trace.id

    def create_span(
        self, trace_id: str, step_name: str, agent_name: str
    ) -> object | None:
        if not self._client:
            return None
        return self._client.span(
            trace_id=trace_id, name=f"{step_name}: {agent_name}"
        )

    def log_generation(
        self,
        trace_id: str,
        span_id: str | None,
        model: str,
        input_text: str,
        output_text: str,
        usage: dict,
    ) -> None:
        if not self._client:
            return
        self._client.generation(
            trace_id=trace_id,
            parent_observation_id=span_id,
            model=model,
            input=input_text[:1000],
            output=output_text[:1000],
            usage=usage,
        )

    def fetch_prompt(
        self, name: str, label: str | None = None
    ) -> dict | None:
        """Fetch a versioned prompt from Langfuse. Returns None if unavailable."""
        if not self._client:
            return None
        try:
            prompt = self._client.get_prompt(name, label=label)
            return {"text": prompt.prompt, "version": prompt.version}
        except Exception:
            return None

    def flush(self) -> None:
        if self._client:
            self._client.flush()
