"""Pure utility functions — no side effects, no I/O."""

import hashlib
import re
from typing import Any

import yaml

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def parse_frontmatter(content: str) -> dict[str, Any]:
    """Extract YAML frontmatter from SKILL.md."""
    m = FRONTMATTER_RE.match(content)
    if not m:
        return {}
    try:
        return yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        return {}


def sha256(content: str) -> str:
    """Hex digest of content string."""
    return hashlib.sha256(content.encode()).hexdigest()
