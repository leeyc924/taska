from dataclasses import dataclass


@dataclass(frozen=True)
class RoutingDecision:
    model: str
    reason: str


class ModelRouter:
    """Routes prompts to the optimal model based on complexity heuristics."""

    SIMPLE_THRESHOLD = 200  # word count
    LONG_THRESHOLD = 500  # word count
    COMPLEX_KEYWORDS = frozenset([
        "analyze", "compare", "design", "architect",
        "evaluate", "trade-off", "trade-offs", "tradeoff",
    ])

    def route(self, prompt: str, model: str = "auto") -> RoutingDecision:
        if model != "auto":
            return RoutingDecision(model=model, reason="explicit_model")

        word_count = len(prompt.split())
        has_complex = any(kw in prompt.lower() for kw in self.COMPLEX_KEYWORDS)

        if has_complex or word_count > self.LONG_THRESHOLD:
            return RoutingDecision(model="claude-opus-4-6", reason="complex_reasoning")

        if word_count >= self.SIMPLE_THRESHOLD:
            return RoutingDecision(model="claude-sonnet-4-6", reason="moderate_complexity")

        return RoutingDecision(model="claude-haiku-4-5", reason="simple_prompt")
