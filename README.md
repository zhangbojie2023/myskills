# myskills

**AI Agent Skill manager — install once, share everywhere.**

`myskills` is a lightweight, **skill-centric** CLI tool that manages AI agent skills. Unlike agent-centric tools that install skills separately per agent, `myskills` stores them in a single directory (`~/.myskills/`) and wires each agent to reference that shared location — no duplication, one source of truth.

## Philosophy

| | Agent-centric (`npx skills`) | **Skill-centric (`myskills`)** |
|---|---|---|
| Storage | One copy per agent | One shared `~/.myskills/` |
| Adding a skill | Install N times | Install once |
| Adding an agent | Re-install all skills | One symlink / config line |
| Dependency | Node.js + npm | Python ≥ 3.11 |

## Installation

```bash
# Clone and install with uv
git clone <repo-url> && cd myskills
uv tool install .

# Or symlink for development
uv tool install --editable .
```

Verify:

```bash
myskills help
```

## Quick Start

```bash
# 1. Wire up all detected agents (Hermes, OpenCode, CodeBuddy)
myskills setup

# 2. Check agent linkage
myskills status

# 3. Install skills
myskills install apifox.com               # well-known discovery
myskills install vercel-labs/agent-skills  # GitHub repo
myskills install https://example.com/skills/my-skill/SKILL.md  # direct URL

# 4. See what's installed
myskills list

# 5. Search for skills on GitHub
myskills search docker
```

## Commands

| Command | Description |
|---|---|
| `myskills install <source>` | Install skills from URL, GitHub repo, or domain |
| `myskills list` | List installed skills |
| `myskills search <query>` | Search GitHub for skills |
| `myskills info <name>` | Show details about an installed skill |
| `myskills update [name]` | Update one or all skills from source |
| `myskills remove <name>` | Remove an installed skill |
| `myskills sync` | Scan disk and index unregistered skills |
| `myskills setup` | One-shot agent linkage for all detected agents |
| `myskills status` | Show agent skill linkage status |

### Install sources

```bash
# Direct URL — downloads a single SKILL.md
myskills install https://apifox.com/.well-known/agent-skills/apifox-cli/SKILL.md

# GitHub repo — discovers all SKILL.md files in the repository
myskills install apifox/apifox-cli-skills

# Well-known discovery — fetches from /.well-known/agent-skills/index.json
myskills install apifox.com

# Pick specific skills from a multi-skill repo
myskills install apifox/apifox-cli-skills --pick 1,3,5

# Force overwrite existing skills
myskills install some/repo --force
```

## Supported Agents

`myskills setup` automatically detects and wires these agents:

| Agent | Method | Link Path |
|---|---|---|
| **Hermes Agent** | Symlink | `~/.hermes/skills/_myskills` → `~/.myskills` |
| **OpenCode** | Config | `~/.config/opencode/opencode.jsonc` `skills.paths` |
| **CodeBuddy Code** | Symlink | `~/.codebuddy/skills/_myskills` → `~/.myskills` |

## Storage Layout

```
~/.myskills/                  # Shared skill directory
├── .index.yaml               # Local skill index (metadata, digest, source)
├── .agents.yaml              # Agent linkage records
├── apifox-cli/
│   └── SKILL.md
├── database-schema-reader/
│   └── SKILL.md
└── ...
```

Each skill lives in its own subdirectory with a `SKILL.md` file — this is the standard format that all agents understand.

## Environment

| Variable | Purpose |
|---|---|
| `GITHUB_TOKEN` | GitHub personal access token (higher API rate limits for search/install) |

## Project Structure

```
myskills/
├── pyproject.toml            # Project config (uv)
├── myskills/                 # Package
│   ├── cli.py                # Typer CLI commands
│   ├── core.py               # Business logic (orchestrates fetch + index + adapters)
│   ├── fetch.py              # HTTP: download, GitHub API, well-known discovery
│   ├── index.py              # YAML-based index + agent config persistence
│   ├── adapters.py           # Agent-specific wiring (Hermes, OpenCode, CodeBuddy)
│   └── utils.py              # Frontmatter parser, SHA256
├── .gitignore
└── README.md
```

## Requirements

- Python ≥ 3.11
- Dependencies: `typer`, `rich`, `pyyaml`

## License

MIT
