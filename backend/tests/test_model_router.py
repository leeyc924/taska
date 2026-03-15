import pytest

from app.services.model_router import ModelRouter


class TestModelRouter:
    def setup_method(self) -> None:
        self.router = ModelRouter()

    def test_route_simple_prompt(self) -> None:
        result = self.router.route("What is 2+2?")
        assert result.model == "claude-haiku-4-5"
        assert result.reason == "simple_prompt"

    def test_route_complex_prompt(self) -> None:
        result = self.router.route(
            "Analyze the trade-offs between microservices and monolith "
            "architecture considering scalability, team structure, "
            "deployment complexity, and data consistency requirements."
        )
        assert result.model in ("claude-sonnet-4-6", "claude-opus-4-6")

    def test_route_moderate_prompt(self) -> None:
        # Long enough but no complex keywords
        prompt = " ".join(["word"] * 250)
        result = self.router.route(prompt)
        assert result.model == "claude-sonnet-4-6"
        assert result.reason == "moderate_complexity"

    def test_route_very_long_prompt(self) -> None:
        prompt = " ".join(["word"] * 600)
        result = self.router.route(prompt)
        assert result.model == "claude-opus-4-6"
        assert result.reason == "complex_reasoning"

    def test_route_with_complex_keyword(self) -> None:
        result = self.router.route("Please design a system for user auth")
        assert result.model in ("claude-sonnet-4-6", "claude-opus-4-6")

    def test_routing_decision_is_frozen(self) -> None:
        result = self.router.route("Hello")
        with pytest.raises(AttributeError):
            result.model = "something-else"  # type: ignore[misc]

    def test_passthrough_when_model_is_not_auto(self) -> None:
        result = self.router.route("Hello", model="claude-sonnet-4-6")
        assert result.model == "claude-sonnet-4-6"
        assert result.reason == "explicit_model"
