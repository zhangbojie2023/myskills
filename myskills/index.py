"""Index management: .index.yaml (skills) + .agents.yaml (agent linkage)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from myskills.utils import parse_frontmatter

MYSKILL_DIR = Path.home() / ".myskills"
INDEX_FILE = MYSKILL_DIR / ".index.yaml"
AGENTS_FILE = MYSKILL_DIR / ".agents.yaml"


# ── Skill Index ──────────────────────────────────────────────────────────────

def _load_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    with open(path) as f:
        return yaml.safe_load(f) or {}


def _save_yaml(data: dict, path: Path) -> None:
    MYSKILL_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w") as f:
        yaml.dump(data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
    tmp.replace(path)


def load_skills() -> dict[str, dict]:
    return _load_yaml(INDEX_FILE).get("skills", {})


def save_skill(name: str, source_url: str, content: str,
               description: str = "", version: str = "unknown") -> None:
    skills = load_skills()
    skills[name] = {
        "name": name,
        "description": description,
        "version": version,
        "source": source_url,
        "installed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "digest": __import__("myskill.utils", fromlist=["sha256"]).sha256(content),
    }
    _save_yaml({"skills": skills}, INDEX_FILE)


def remove_skill(name: str) -> bool:
    skills = load_skills()
    if name not in skills:
        return False
    del skills[name]
    _save_yaml({"skills": skills}, INDEX_FILE)
    return True


def get_skill(name: str) -> dict | None:
    return load_skills().get(name)


# ── Agent Config ─────────────────────────────────────────────────────────────

def load_agents() -> dict[str, dict]:
    return _load_yaml(AGENTS_FILE).get("agents", {})


def save_agent(agent_id: str, status: str, details: dict[str, Any]) -> None:
    agents = load_agents()
    agents[agent_id] = {"status": status, **details}
    _save_yaml({"agents": agents}, AGENTS_FILE)


def all_agents_ready() -> bool:
    return all(a.get("status") == "linked" for a in load_agents().values())
