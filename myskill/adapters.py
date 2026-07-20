"""Agent adapters — detect and wire skill references for each agent.

Each adapter knows how to:
  1. Detect whether the agent exists on this system
  2. Create/fix the linkage so the agent finds skills in ~/.myskills/
  3. Report its status

Supported agents:
  - Hermes      → symlink:  ~/.hermes/skills/_myskills → ~/.myskills
  - OpenCode    → config:   skills.paths in ~/.config/opencode/opencode.jsonc
  - CodeBuddy   → symlink:  ~/.codebuddy/skills/_myskills → ~/.myskills
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

MYSKILL_DIR = Path.home() / ".myskills"


# ── Base ─────────────────────────────────────────────────────────────────────

@dataclass
class AgentAdapter:
    id: ClassVar[str]
    name: ClassVar[str]
    method: ClassVar[str]  # "symlink" | "config"

    @classmethod
    def detected(cls) -> bool:
        raise NotImplementedError

    @classmethod
    def setup(cls) -> dict:
        """Create linkage. Returns {status, message, details}."""
        raise NotImplementedError

    @classmethod
    def status(cls) -> dict:
        if not cls.detected():
            return {"status": "not_found", "message": f"{cls.name} not installed"}
        return cls._check_linkage()

    @classmethod
    def _check_linkage(cls) -> dict:
        raise NotImplementedError


# ── Symlink-based adapters ───────────────────────────────────────────────────

class SymlinkAdapter(AgentAdapter):
    method = "symlink"
    link_name: ClassVar[str] = "_myskills"

    @classmethod
    def _link_path(cls) -> Path:
        raise NotImplementedError

    @classmethod
    def _check_linkage(cls) -> dict:
        lp = cls._link_path()
        path_str = str(lp)
        if lp.is_symlink() and lp.resolve() == MYSKILL_DIR.resolve():
            return {"status": "linked", "message": "✓ symlink OK",
                    "path": f"{path_str} → {MYSKILL_DIR}"}
        if lp.is_symlink():
            return {"status": "mislinked", "message": f"Symlink exists but points to {lp.resolve()}",
                    "path": f"{path_str} → {lp.resolve()}"}
        if lp.exists():
            return {"status": "conflict", "message": f"Path exists but is not a symlink (not managed by myskill)",
                    "path": path_str}
        return {"status": "not_linked", "message": "Symlink not found",
                "path": path_str}

    @classmethod
    def setup(cls) -> dict:
        lp = cls._link_path()
        path_str = str(lp)
        lp.parent.mkdir(parents=True, exist_ok=True)
        if lp.is_symlink() and lp.resolve() == MYSKILL_DIR.resolve():
            return {"status": "linked", "message": "Already linked",
                    "path": f"{path_str} → {MYSKILL_DIR}"}
        if lp.exists() or lp.is_symlink():
            lp.unlink()
        lp.symlink_to(MYSKILL_DIR)
        return {"status": "linked", "message": f"Created symlink",
                "path": f"{path_str} → {MYSKILL_DIR}"}


class HermesAdapter(SymlinkAdapter):
    id = "hermes"
    name = "Hermes Agent"

    @classmethod
    def detected(cls) -> bool:
        return (Path.home() / ".hermes").exists()

    @classmethod
    def _link_path(cls) -> Path:
        return Path.home() / ".hermes" / "skills" / "_myskills"


class CodeBuddyAdapter(SymlinkAdapter):
    id = "codebuddy"
    name = "CodeBuddy Code"

    @classmethod
    def detected(cls) -> bool:
        return (Path.home() / ".codebuddy").exists()

    @classmethod
    def _link_path(cls) -> Path:
        return Path.home() / ".codebuddy" / "skills" / "_myskills"


# ── Config-based adapter ─────────────────────────────────────────────────────

class OpenCodeAdapter(AgentAdapter):
    id = "opencode"
    name = "OpenCode"
    method = "config"

    CONFIG_PATH = Path.home() / ".config" / "opencode" / "opencode.jsonc"

    @classmethod
    def detected(cls) -> bool:
        return cls.CONFIG_PATH.exists()

    @classmethod
    def setup(cls) -> dict:
        if not cls.detected():
            return {"status": "not_found", "message": "OpenCode config not found",
                    "path": str(cls.CONFIG_PATH)}
        try:
            config = cls._read_config()
            paths: list = config.get("skills", {}).get("paths", [])
            myskill_str = str(MYSKILL_DIR)
            if myskill_str in paths or "~/.myskills" in paths:
                return {"status": "linked", "message": "~/.myskills already in skills.paths",
                        "path": f"{cls.CONFIG_PATH} → skills.paths includes ~/.myskills"}
            paths.append("~/.myskills")
            cls._write_config(config)
            return {"status": "linked", "message": "Added ~/.myskills to skills.paths",
                    "path": f"{cls.CONFIG_PATH} → skills.paths includes ~/.myskills"}
        except Exception as e:
            return {"status": "error", "message": str(e),
                    "path": str(cls.CONFIG_PATH)}

    @classmethod
    def _check_linkage(cls) -> dict:
        try:
            config = cls._read_config()
            paths = config.get("skills", {}).get("paths", [])
            if "~/.myskills" in paths or str(MYSKILL_DIR) in paths:
                return {"status": "linked", "message": "✓ ~/.myskills in skills.paths",
                        "path": f"{cls.CONFIG_PATH} → skills.paths includes ~/.myskills"}
            return {"status": "not_linked", "message": "~/.myskills not in skills.paths",
                    "path": str(cls.CONFIG_PATH)}
        except Exception as e:
            return {"status": "error", "message": str(e),
                    "path": str(cls.CONFIG_PATH)}

    @classmethod
    def _read_config(cls) -> dict:
        raw = cls.CONFIG_PATH.read_text()
        # Strip line comments (but not :// URLs)
        clean = re.sub(r"(?<!:)//.*$", "", raw, flags=re.MULTILINE)
        clean = re.sub(r"/\*.*?\*/", "", clean, flags=re.DOTALL)
        # Strip trailing commas before ] or }
        clean = re.sub(r",\s*([}\]])", r"\1", clean)
        return json.loads(clean)

    @classmethod
    def _write_config(cls, config: dict) -> None:
        content = json.dumps(config, indent=2, ensure_ascii=False)
        cls.CONFIG_PATH.write_text(content + "\n")


# ── Registry ─────────────────────────────────────────────────────────────────

ALL_ADAPTERS: list[type[AgentAdapter]] = [HermesAdapter, OpenCodeAdapter, CodeBuddyAdapter]


def detect_agents() -> list[type[AgentAdapter]]:
    return [a for a in ALL_ADAPTERS if a.detected()]


def status_all() -> list[dict]:
    return [{"id": a.id, "name": a.name, "method": a.method, **a.status()} for a in ALL_ADAPTERS]


def setup_all() -> list[dict]:
    results = []
    for a in ALL_ADAPTERS:
        result = {"id": a.id, "name": a.name, "detected": a.detected()}
        if a.detected():
            result.update(a.setup())
        else:
            result.update({"status": "not_found", "message": f"{a.name} not installed"})
        results.append(result)
    return results
