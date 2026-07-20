"""Business logic — pure functions called by CLI commands.

Orchestrates fetch, index, and adapters modules.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from myskill import adapters, fetch, index
from myskill.utils import parse_frontmatter, sha256

MYSKILL_DIR = Path.home() / ".myskills"


# ── Install ──────────────────────────────────────────────────────────────────

def resolve_source(source: str) -> list[dict]:
    """Resolve a source string into a list of {name, url, description} dicts."""
    if source.startswith(("http://", "https://")):
        return [{"name": _name_from_url(source), "url": source, "description": ""}]
    if "/" in source and "." not in source.split("/")[0]:
        owner, repo = source.split("/", 1)
        return fetch.discover_github(owner, repo)
    if "." in source and "/" not in source and not source.startswith(("http", "github")):
        return fetch.discover_wellknown(source)
    raise ValueError(f"Cannot parse source: {source}")


def install_skills(source: str, force: bool = False,
                   pick: list[int] | None = None) -> dict:
    """Install skills from source. Returns {installed, skipped, failed, skills}."""
    results = {"installed": 0, "skipped": 0, "failed": 0, "skills": []}

    try:
        discovered = resolve_source(source)
    except Exception as e:
        results["error"] = str(e)
        return results

    if not discovered:
        results["error"] = "No skills found"
        return results

    if pick and len(discovered) > 1:
        discovered = [discovered[i - 1] for i in pick if 1 <= i <= len(discovered)]

    for skill in discovered:
        name = skill.get("name", "unnamed")
        url = skill.get("url", "")
        entry = {"name": name, "url": url}

        if not url:
            entry["error"] = "No URL"; results["failed"] += 1
            results["skills"].append(entry); continue

        if (MYSKILL_DIR / name).exists() and not force:
            entry["status"] = "skipped"; results["skipped"] += 1
            results["skills"].append(entry); continue

        try:
            content = fetch.download_skill(url)
        except Exception as e:
            entry["error"] = f"download: {e}"; results["failed"] += 1
            results["skills"].append(entry); continue

        fm = parse_frontmatter(content)
        version = fm.get("version", "unknown")
        description = skill.get("description") or fm.get("description", "")

        (MYSKILL_DIR / name).mkdir(parents=True, exist_ok=True)
        (MYSKILL_DIR / name / "SKILL.md").write_text(content)

        index.save_skill(name, url, content, description, version)
        entry["status"] = "installed"; entry["version"] = version; entry["description"] = description
        results["installed"] += 1
        results["skills"].append(entry)

    return results


# ── List / Info / Remove ─────────────────────────────────────────────────────

def list_skills() -> dict[str, dict]:
    return index.load_skills()


def remove_skill(name: str) -> bool:
    dir_ = MYSKILL_DIR / name
    if dir_.exists():
        shutil.rmtree(dir_)
    return index.remove_skill(name)


def skill_info(name: str) -> dict | None:
    info = index.get_skill(name)
    if info:
        exists = (MYSKILL_DIR / name / "SKILL.md").exists()
        info["file_exists"] = exists
    return info


# ── Search ───────────────────────────────────────────────────────────────────

def search_skills(query: str) -> list[dict]:
    return fetch.search_github(query)


# ── Update ───────────────────────────────────────────────────────────────────

def update_skills(name: str | None = None) -> dict:
    """Update one or all skills. Returns {updated, unchanged, failed, skills}."""
    skills = index.load_skills()
    names = [name] if name else list(skills.keys())
    result = {"updated": 0, "unchanged": 0, "failed": 0, "skills": []}

    for n in names:
        info = skills.get(n)
        entry = {"name": n}
        if not info or not info.get("source"):
            entry["status"] = "no_source"; result["failed"] += 1
            result["skills"].append(entry); continue

        try:
            content = fetch.download_skill(info["source"])
        except Exception as e:
            entry["error"] = str(e); result["failed"] += 1
            result["skills"].append(entry); continue

        new_digest = sha256(content)
        if new_digest == info.get("digest"):
            entry["status"] = "unchanged"; result["unchanged"] += 1
            result["skills"].append(entry); continue

        fm = parse_frontmatter(content)
        version = fm.get("version", "unknown")
        (MYSKILL_DIR / n / "SKILL.md").write_text(content)
        index.save_skill(n, info["source"], content, info.get("description", ""), version)
        entry["status"] = "updated"; entry["version"] = version
        result["updated"] += 1
        result["skills"].append(entry)

    return result


# ── Agent management ─────────────────────────────────────────────────────────

def setup_agents() -> list[dict]:
    return adapters.setup_all()


def agent_status() -> list[dict]:
    return adapters.status_all()


def _name_from_url(url: str) -> str:
    from urllib.parse import urlparse
    parsed = urlparse(url)
    return Path(parsed.path).parent.name or Path(parsed.path).stem
