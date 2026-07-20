"""Network operations: download, GitHub API, well-known discovery."""

from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

USER_AGENT = "myskill/0.2.0"


def _http_get(url: str, timeout: int = 30) -> str:
    """HTTP GET, returns body string."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def _github_headers() -> dict:
    h = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github.v3+json"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


# ── Download ─────────────────────────────────────────────────────────────────

def download_skill(url: str) -> str:
    """Download SKILL.md content from URL."""
    return _http_get(url)


# ── Well-known Discovery ─────────────────────────────────────────────────────

def discover_wellknown(domain: str) -> list[dict]:
    """Fetch skills index from /.well-known/agent-skills/index.json."""
    url = f"https://{domain}/.well-known/agent-skills/index.json"
    try:
        data = json.loads(_http_get(url, timeout=20))
    except Exception as e:
        raise RuntimeError(f"Failed to fetch {url}: {e}") from e

    results = []
    for skill in data.get("skills", []):
        results.append({
            "name": skill.get("name", ""),
            "url": skill.get("url", ""),
            "description": skill.get("description", ""),
            "digest": skill.get("digest", ""),
        })
    return results


# ── GitHub Discovery ─────────────────────────────────────────────────────────

def discover_github(owner: str, repo: str) -> list[dict]:
    """Find all SKILL.md files in a GitHub repo."""
    query = f"SKILL.md+in:path+repo:{owner}/{repo}"
    url = f"https://api.github.com/search/code?q={query}"

    try:
        req = urllib.request.Request(url, headers=_github_headers())
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API error ({e.code}): {json.loads(body).get('message', body[:100])}")
    except Exception as e:
        raise RuntimeError(f"Request failed: {e}") from e

    results = []
    for item in data.get("items", []):
        path = item.get("path", "")
        if not path.endswith("SKILL.md"):
            continue
        parts = Path(path).parts
        skill_name = parts[-2] if len(parts) >= 2 else Path(path).stem
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/main/{path}"
        results.append({"name": skill_name, "url": raw_url, "path": path})
    return results


# ── Search ───────────────────────────────────────────────────────────────────

def search_github(query: str, limit: int = 20) -> list[dict]:
    """Search GitHub for SKILL.md files matching query."""
    url = (f"https://api.github.com/search/code"
           f"?q=SKILL.md+in:path+{urllib.request.quote(query)}"
           f"&per_page={limit}")

    try:
        req = urllib.request.Request(url, headers=_github_headers())
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        msg = json.loads(body).get("message", body[:100])
        raise RuntimeError(f"GitHub API error ({e.code}): {msg}")
    except Exception as e:
        raise RuntimeError(f"Request failed: {e}") from e

    results = []
    for item in data.get("items", []):
        full_name = item["repository"]["full_name"]
        path = item["path"]
        skill_name = Path(path).parent.name or Path(path).stem
        results.append({
            "name": skill_name,
            "repo": full_name,
            "path": path,
            "html_url": item["html_url"],
        })
    return results
