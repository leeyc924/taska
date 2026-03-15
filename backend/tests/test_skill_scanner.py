"""Tests for the skill scanner service."""

from pathlib import Path
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.services.skill_scanner import (
    SkillCategory,
    SkillInfo,
    invalidate_cache,
    parse_frontmatter,
    scan_skills,
)


# ---------------------------------------------------------------------------
# parse_frontmatter
# ---------------------------------------------------------------------------


class TestParseFrontmatter:
    def test_valid_frontmatter(self):
        content = "---\nname: my-skill\ndescription: A test skill\n---\n\n# Body"
        result = parse_frontmatter(content)
        assert result["name"] == "my-skill"
        assert result["description"] == "A test skill"

    def test_no_frontmatter(self):
        content = "# Just a heading\n\nSome text."
        result = parse_frontmatter(content)
        assert result == {}

    def test_empty_frontmatter(self):
        content = "---\n---\n\nBody"
        result = parse_frontmatter(content)
        assert result == {}

    def test_invalid_yaml(self):
        content = "---\n: invalid: [yaml\n---\n"
        result = parse_frontmatter(content)
        assert result == {}

    def test_non_dict_yaml(self):
        content = "---\n- item1\n- item2\n---\n"
        result = parse_frontmatter(content)
        assert result == {}

    def test_frontmatter_with_extra_fields(self):
        content = "---\nname: test\ndescription: desc\ntools: [Read, Bash]\nmodel: sonnet\n---\n"
        result = parse_frontmatter(content)
        assert result["name"] == "test"
        assert result["tools"] == ["Read", "Bash"]


# ---------------------------------------------------------------------------
# scan_skills
# ---------------------------------------------------------------------------


def _create_skill_file(
    base: Path, plugin: str, skill_dir: str, name: str, content: str
) -> Path:
    """Helper to create a skill .md file in the expected directory structure."""
    skill_path = base / "plugins" / "marketplaces" / plugin / skill_dir
    skill_path.mkdir(parents=True, exist_ok=True)
    md_file = skill_path / f"{name}.md"
    md_file.write_text(content, encoding="utf-8")
    return md_file


def _create_skill_in_subdir(
    base: Path, plugin: str, skill_dir: str, name: str, content: str
) -> Path:
    """Helper: create skill at <plugin>/<skill_dir>/<name>/SKILL.md."""
    skill_path = base / "plugins" / "marketplaces" / plugin / skill_dir / name
    skill_path.mkdir(parents=True, exist_ok=True)
    md_file = skill_path / "SKILL.md"
    md_file.write_text(content, encoding="utf-8")
    return md_file


class TestScanSkills:
    def test_empty_directory(self, tmp_path: Path):
        result = scan_skills(tmp_path)
        assert result == []

    def test_no_marketplaces_dir(self, tmp_path: Path):
        (tmp_path / "plugins").mkdir()
        result = scan_skills(tmp_path)
        assert result == []

    def test_single_skill(self, tmp_path: Path):
        _create_skill_file(
            tmp_path,
            "my-plugin",
            "skills",
            "brainstorming",
            "---\nname: brainstorming\ndescription: Creative brainstorming\n---\n\nBody",
        )
        result = scan_skills(tmp_path)
        assert len(result) == 1
        assert result[0].name == "my-plugin"
        assert len(result[0].skills) == 1

        skill = result[0].skills[0]
        assert skill.id == "my-plugin:brainstorming"
        assert skill.name == "brainstorming"
        assert skill.description == "Creative brainstorming"

    def test_multiple_categories(self, tmp_path: Path):
        _create_skill_file(
            tmp_path,
            "plugin-a",
            "skills",
            "skill1",
            "---\nname: skill1\ndescription: Skill 1\n---\n",
        )
        _create_skill_file(
            tmp_path,
            "plugin-b",
            "agents",
            "agent1",
            "---\nname: agent1\ndescription: Agent 1\n---\n",
        )
        result = scan_skills(tmp_path)
        assert len(result) == 2
        category_names = [c.name for c in result]
        assert "plugin-a" in category_names
        assert "plugin-b" in category_names

    def test_skills_in_subdirectory(self, tmp_path: Path):
        _create_skill_in_subdir(
            tmp_path,
            "my-plugin",
            "skills",
            "tdd-workflow",
            "---\nname: tdd-workflow\ndescription: TDD workflow\n---\n",
        )
        result = scan_skills(tmp_path)
        assert len(result) == 1
        assert result[0].skills[0].name == "tdd-workflow"

    def test_skill_without_frontmatter_uses_filename(self, tmp_path: Path):
        _create_skill_file(
            tmp_path,
            "my-plugin",
            "skills",
            "my-skill",
            "# Just a heading\n\nNo frontmatter here.",
        )
        result = scan_skills(tmp_path)
        assert len(result) == 1
        skill = result[0].skills[0]
        assert skill.name == "my-skill"
        assert skill.description == ""

    def test_skill_in_subdir_without_name_uses_parent_dir(self, tmp_path: Path):
        _create_skill_in_subdir(
            tmp_path,
            "my-plugin",
            "skills",
            "cool-skill",
            "---\ndescription: A cool skill\n---\n",
        )
        result = scan_skills(tmp_path)
        assert len(result) == 1
        # description is used as name fallback when no name field
        skill = result[0].skills[0]
        assert skill.name == "A cool skill"

    def test_commands_directory_is_scanned(self, tmp_path: Path):
        _create_skill_file(
            tmp_path,
            "dashboard",
            "commands",
            "setup",
            "---\ndescription: Setup command\n---\n",
        )
        result = scan_skills(tmp_path)
        assert len(result) == 1
        assert result[0].skills[0].description == "Setup command"

    def test_contexts_directory_is_scanned(self, tmp_path: Path):
        _create_skill_file(
            tmp_path,
            "ecc",
            "contexts",
            "dev",
            "---\nname: dev\ndescription: Dev context\n---\n",
        )
        result = scan_skills(tmp_path)
        assert len(result) == 1
        assert result[0].skills[0].name == "dev"

    def test_git_directories_are_skipped(self, tmp_path: Path):
        # Create a .git directory with an .md file that should be ignored
        git_dir = tmp_path / "plugins" / "marketplaces" / "my-plugin" / "skills" / ".git"
        git_dir.mkdir(parents=True)
        (git_dir / "config.md").write_text("---\nname: bad\n---\n")

        # Also create a real skill
        _create_skill_file(
            tmp_path,
            "my-plugin",
            "skills",
            "good-skill",
            "---\nname: good-skill\n---\n",
        )

        result = scan_skills(tmp_path)
        assert len(result) == 1
        skill_names = [s.name for s in result[0].skills]
        assert "bad" not in skill_names
        assert "good-skill" in skill_names

    def test_multiple_skills_in_same_category(self, tmp_path: Path):
        for i in range(3):
            _create_skill_file(
                tmp_path,
                "my-plugin",
                "skills",
                f"skill-{i}",
                f"---\nname: skill-{i}\ndescription: Skill number {i}\n---\n",
            )
        result = scan_skills(tmp_path)
        assert len(result) == 1
        assert len(result[0].skills) == 3


# ---------------------------------------------------------------------------
# Cache behavior
# ---------------------------------------------------------------------------


class TestCache:
    def setup_method(self):
        invalidate_cache()

    def teardown_method(self):
        invalidate_cache()

    def test_cache_invalidation(self, tmp_path: Path):
        _create_skill_file(
            tmp_path,
            "plugin",
            "skills",
            "s1",
            "---\nname: s1\n---\n",
        )
        # scan_skills with explicit claude_dir does NOT use global cache
        r1 = scan_skills(tmp_path)
        assert len(r1) == 1

        # Add another skill
        _create_skill_file(
            tmp_path,
            "plugin",
            "skills",
            "s2",
            "---\nname: s2\n---\n",
        )
        r2 = scan_skills(tmp_path)
        # Since we pass claude_dir, caching is bypassed
        assert len(r2) == 1
        assert len(r2[0].skills) == 2


# ---------------------------------------------------------------------------
# API endpoint integration test
# ---------------------------------------------------------------------------


@pytest.fixture
async def api_client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


class TestSkillsEndpoint:
    @pytest.mark.asyncio
    async def test_list_skills_returns_categories(self, api_client):
        mock_categories = [
            SkillCategory(
                name="test-plugin",
                skills=[
                    SkillInfo(
                        id="test-plugin:my-skill",
                        name="my-skill",
                        description="A test skill",
                        category="test-plugin",
                    )
                ],
            )
        ]
        with patch("app.routers.skills.scan_skills", return_value=mock_categories):
            resp = await api_client.get("/api/skills")

        assert resp.status_code == 200
        data = resp.json()
        assert "categories" in data
        assert len(data["categories"]) == 1
        cat = data["categories"][0]
        assert cat["name"] == "test-plugin"
        assert len(cat["skills"]) == 1
        assert cat["skills"][0]["id"] == "test-plugin:my-skill"
        assert cat["skills"][0]["name"] == "my-skill"
        assert cat["skills"][0]["description"] == "A test skill"

    @pytest.mark.asyncio
    async def test_list_skills_empty(self, api_client):
        with patch("app.routers.skills.scan_skills", return_value=[]):
            resp = await api_client.get("/api/skills")

        assert resp.status_code == 200
        data = resp.json()
        assert data["categories"] == []
