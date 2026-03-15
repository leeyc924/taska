"""Scan ~/.claude/ for installed skill .md files and parse their metadata."""

import re
import time
from pathlib import Path
from typing import NamedTuple

import yaml


class SkillInfo(NamedTuple):
    id: str
    name: str
    description: str
    category: str


class SkillCategory(NamedTuple):
    name: str
    skills: list[SkillInfo]


# ---------------------------------------------------------------------------
# Frontmatter parsing
# ---------------------------------------------------------------------------

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---", re.DOTALL)


def parse_frontmatter(content: str) -> dict[str, str]:
    """Extract YAML frontmatter from a markdown string.

    Returns an empty dict if the file has no valid frontmatter.
    """
    match = _FRONTMATTER_RE.match(content)
    if not match:
        return {}
    try:
        data = yaml.safe_load(match.group(1))
        if isinstance(data, dict):
            return data
        return {}
    except yaml.YAMLError:
        return {}


# ---------------------------------------------------------------------------
# Directory scanning
# ---------------------------------------------------------------------------

# Directories inside plugin repos that typically contain skill-like .md files.
_SKILL_DIRS = {"skills", "commands", "agents", "contexts"}

# Directories / patterns to skip entirely during traversal.
_SKIP_DIRS = {".git", "node_modules", "__pycache__", "cache", "dist", ".opencode", ".cursor"}


def _category_from_path(plugin_root: Path, md_path: Path) -> str:
    """Derive a human-readable category from the plugin directory name."""
    try:
        relative = md_path.relative_to(plugin_root)
        # The first component is the plugin directory name.
        return relative.parts[0]
    except (ValueError, IndexError):
        return "unknown"


def _scan_directory(base_dir: Path) -> list[SkillInfo]:
    """Recursively walk *base_dir* looking for skill .md files with frontmatter."""
    results: list[SkillInfo] = []

    if not base_dir.is_dir():
        return results

    # We expect structure like: base_dir/<plugin>/<skill_dir>/<skill_name>/SKILL.md
    # or base_dir/<plugin>/<skill_dir>/<skill>.md
    for plugin_dir in sorted(base_dir.iterdir()):
        if not plugin_dir.is_dir() or plugin_dir.name in _SKIP_DIRS:
            continue

        category = plugin_dir.name

        for skill_dir_name in _SKILL_DIRS:
            skill_dir = plugin_dir / skill_dir_name
            if not skill_dir.is_dir():
                continue

            for md_file in sorted(skill_dir.rglob("*.md")):
                # Skip files in hidden / excluded subdirectories.
                if any(part in _SKIP_DIRS for part in md_file.parts):
                    continue

                try:
                    content = md_file.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue

                meta = parse_frontmatter(content)
                name = meta.get("name") or meta.get("description", "")
                if not name:
                    # Fall back to filename stem.
                    name = md_file.stem if md_file.stem.upper() != "SKILL" else md_file.parent.name

                description = meta.get("description", "")
                skill_id = f"{category}:{name}"

                results.append(
                    SkillInfo(
                        id=skill_id,
                        name=name,
                        description=description,
                        category=category,
                    )
                )

    return results


# ---------------------------------------------------------------------------
# Caching
# ---------------------------------------------------------------------------

_CACHE_TTL_SECONDS = 5 * 60

_cached_categories: list[SkillCategory] | None = None
_cached_at: float = 0.0


def _build_categories(skills: list[SkillInfo]) -> list[SkillCategory]:
    """Group flat skill list into categories, preserving order."""
    by_category: dict[str, list[SkillInfo]] = {}
    for skill in skills:
        by_category.setdefault(skill.category, []).append(skill)

    return [
        SkillCategory(name=cat, skills=cat_skills)
        for cat, cat_skills in by_category.items()
    ]


def scan_skills(claude_dir: Path | None = None) -> list[SkillCategory]:
    """Return categorized skills from ``~/.claude/``.

    Results are cached in-memory for 5 minutes. Pass *claude_dir* to
    override the default ``~/.claude/`` location (useful for testing).
    """
    global _cached_categories, _cached_at  # noqa: PLW0603

    now = time.monotonic()
    if (
        claude_dir is None
        and _cached_categories is not None
        and (now - _cached_at) < _CACHE_TTL_SECONDS
    ):
        return _cached_categories

    base = claude_dir or Path.home() / ".claude"
    marketplace_dir = base / "plugins" / "marketplaces"

    skills = _scan_directory(marketplace_dir)
    categories = _build_categories(skills)

    # Only persist to global cache when using the real directory.
    if claude_dir is None:
        _cached_categories = categories
        _cached_at = now

    return categories


def invalidate_cache() -> None:
    """Force the next ``scan_skills`` call to re-scan the filesystem."""
    global _cached_categories, _cached_at  # noqa: PLW0603
    _cached_categories = None
    _cached_at = 0.0
