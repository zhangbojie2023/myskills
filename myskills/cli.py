"""CLI entry point — Typer commands with Rich output."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from myskills import core
from myskills.index import MYSKILL_DIR

app = typer.Typer(
    name="myskill",
    help="AI Agent Skill manager — install once, share everywhere.",
    no_args_is_help=True,
    rich_markup_mode="rich",
)
console = Console()


# ── Helpers ──────────────────────────────────────────────────────────────────

def _summary_line(installed: int, skipped: int, failed: int) -> str:
    parts = []
    if installed: parts.append(f"[green]{installed} installed[/]")
    if skipped:   parts.append(f"[yellow]{skipped} skipped[/]")
    if failed:    parts.append(f"[red]{failed} failed[/]")
    return ", ".join(parts) if parts else "nothing changed"


def _agent_table(results: list[dict]) -> Table:
    t = Table(title="Agent Skill Linkage", title_style="bold")
    t.add_column("Agent", style="cyan")
    t.add_column("Method", style="dim")
    t.add_column("Status", style="green")
    t.add_column("Path", style="dim")
    for r in results:
        icon = {"linked": "✓", "not_linked": "✗", "not_found": "−",
                "conflict": "⚠", "error": "✗", "mislinked": "⚠"}.get(r.get("status", ""), "?")
        status_style = {"linked": "green", "not_linked": "yellow",
                        "not_found": "dim", "conflict": "red",
                        "error": "red", "mislinked": "yellow"}.get(r.get("status", ""), "")
        t.add_row(r["name"], r.get("method", ""),
                  f"[{status_style}]{icon} {r['status']}[/]",
                  r.get("path", r.get("message", "")))
    return t


# ── install ──────────────────────────────────────────────────────────────────

@app.command()
def install(
    source: Annotated[str, typer.Argument(help="URL, owner/repo, or domain name")],
    force: Annotated[bool, typer.Option("--force", "-f", help="Overwrite existing skills")] = False,
    pick: Annotated[Optional[str], typer.Option("--pick", "-p",
        help="Select skills by number (e.g. '1,3,5')")] = None,
):
    """Install skill(s) from a source.

    \b
    Source formats:
      https://.../SKILL.md   — Direct URL
      owner/repo             — GitHub repository
      example.com            — Well-known discovery
    """
    pick_indices = None
    if pick:
        pick_indices = [int(x.strip()) for x in pick.split(",") if x.strip().isdigit()]

    # Quick preview of what will be installed (without actually installing)
    try:
        discovered = core.resolve_source(source)
    except Exception as e:
        console.print(f"[red]Error:[/] {e}")
        raise typer.Exit(1)

    if not discovered:
        console.print("[yellow]No skills found.[/]")
        raise typer.Exit(1)

    if pick_indices:
        discovered = [discovered[i - 1] for i in pick_indices if 1 <= i <= len(discovered)]
    elif len(discovered) > 1 and not force:
        console.print(f"\nFound [bold]{len(discovered)}[/] skill(s) from [cyan]{source}[/]:\n")
        for i, s in enumerate(discovered, 1):
            console.print(f"  {i:2}. [bold]{s['name']}[/]")
        console.print("\n  Use [bold]--pick 1,3,5[/] to select, or [bold]--force[/] to install all.")
        raise typer.Exit(0)

    if pick_indices:
        discovered = pick_indices  # already resolved above

    result = core.install_skills(source, force=force, pick=pick_indices)

    if "error" in result and not result.get("installed"):
        console.print(f"[red]Error:[/] {result['error']}")
        raise typer.Exit(1)

    for s in result["skills"]:
        if s.get("status") == "installed":
            console.print(f"  [green]✓[/] {s['name']} (v{s.get('version', '?')})")
        elif s.get("status") == "skipped":
            console.print(f"  [dim]• {s['name']} (already installed)[/]")
        else:
            console.print(f"  [red]✗[/] {s['name']}: {s.get('error', 'unknown')}")

    console.print(f"\n{_summary_line(result['installed'], result['skipped'], result['failed'])}")
    console.print(f"[dim]Skills directory: {MYSKILL_DIR}/[/]")
    console.print("[dim]Tip: run [bold]myskills status[/] to check agent linkage.[/]")


# ── list ─────────────────────────────────────────────────────────────────────

@app.command("list")
def list_cmd():
    """List installed skills."""
    skills = core.list_skills()
    orphans = core.find_orphans()

    if not skills and not orphans["orphans"]:
        console.print("[dim]No skills installed.[/]")
        console.print(f"[dim]Directory: {MYSKILL_DIR}/[/]")
        return

    if skills:
        console.print(f"\n[bold]{len(skills)} skill(s)[/] indexed in {MYSKILL_DIR}/\n")
        for name, info in sorted(skills.items()):
            ver = info.get("version", "?")
            desc = info.get("description", "")
            installed = info.get("installed_at", "")[:10]
            source = info.get("source", "")
            flagged = " [yellow](not on disk)[/]" if name in orphans["dangling"] else ""
            file_exists = MYSKILL_DIR / name / "SKILL.md"
            flagged = " [yellow](missing on disk)[/]" if not file_exists.exists() else ""
            console.print(Panel(
                f"[bold cyan]{name}[/]{flagged}  [dim]v{ver}  │  {installed}[/]\n"
                f"{desc}\n"
                f"[dim]source: {source}[/]",
                expand=False,
            ))

    if orphans["orphans"]:
        console.print(f"\n[yellow]{len(orphans['orphans'])} unindexed skill(s) on disk[/] (run [bold]myskills sync[/] to index):\n")
        for name in orphans["orphans"]:
            console.print(f"  [dim]•[/] {name}")
    if orphans["dangling"]:
        console.print(f"\n[red]{len(orphans['dangling'])} indexed but missing from disk[/]:\n")
        for name in orphans["dangling"]:
            console.print(f"  [dim]•[/] {name}")


# ── info ─────────────────────────────────────────────────────────────────────

@app.command()
def info(name: Annotated[str, typer.Argument(help="Skill name")]):
    """Show details about an installed skill."""
    s = core.skill_info(name)
    if not s:
        console.print(f"[red]'{name}' not found.[/]")
        raise typer.Exit(1)

    file_ok = "✓" if s.get("file_exists") else "[red]✗ MISSING[/]"
    console.print(f"[bold]{name}[/]\n")
    console.print(f"  Version:     {s.get('version', '?')}")
    console.print(f"  Description: {s.get('description', '')}")
    console.print(f"  Source:      {s.get('source', '')}")
    console.print(f"  Installed:   {s.get('installed_at', '')}")
    console.print(f"  Digest:      {s.get('digest', '')[:16]}...")
    console.print(f"  File:        {MYSKILL_DIR / name / 'SKILL.md'} ({file_ok})")


# ── remove ───────────────────────────────────────────────────────────────────

@app.command()
def remove(name: Annotated[str, typer.Argument(help="Skill name to remove")]):
    """Remove an installed skill."""
    if not (MYSKILL_DIR / name).exists():
        console.print(f"[red]'{name}' is not installed.[/]")
        raise typer.Exit(1)
    core.remove_skill(name)
    console.print(f"[green]✓[/] Removed: {name}")


# ── search ───────────────────────────────────────────────────────────────────

@app.command()
def search(query: Annotated[str, typer.Argument(help="Search query")]):
    """Search for skills on GitHub."""
    try:
        results = core.search_skills(query)
    except Exception as e:
        console.print(f"[red]Search failed:[/] {e}")
        console.print("[dim]Tip: set GITHUB_TOKEN for higher rate limits.[/]")
        raise typer.Exit(1)

    if not results:
        console.print("[dim]No results.[/]")
        return

    # Group by repo
    repos: dict[str, list] = {}
    for r in results:
        repos.setdefault(r["repo"], []).append(r)

    console.print(f"\nFound [bold]{len(results)}[/] skill(s) for '[cyan]{query}[/]':\n")
    for repo, items in repos.items():
        console.print(f"  [bold]{repo}[/] ({len(items)})")
        for it in items[:3]:
            console.print(f"    • {it['name']}  [dim]{it['path']}[/]")
        if len(items) > 3:
            console.print(f"    [dim]... and {len(items) - 3} more[/]")
    console.print(f"\n[dim]To install: [bold]myskills install <owner/repo>[/][/]")


# ── update ───────────────────────────────────────────────────────────────────

@app.command()
def update(
    name: Annotated[Optional[str], typer.Argument(help="Skill name (omit to update all)")] = None,
):
    """Update installed skill(s) from their original source."""
    result = core.update_skills(name)

    for s in result["skills"]:
        if s.get("status") == "updated":
            console.print(f"  [green]✓[/] {s['name']} → v{s.get('version', '?')}")
        elif s.get("status") == "unchanged":
            console.print(f"  [dim]• {s['name']} (up to date)[/]")
        else:
            console.print(f"  [red]✗[/] {s['name']}: {s.get('error', 'unknown')}")

    console.print(f"\n{_summary_line(result['updated'], result['unchanged'], result['failed'])}")


# ── sync ─────────────────────────────────────────────────────────────────────

@app.command()
def sync():
    """Scan disk for unindexed skills and add them to the index."""
    orphans = core.find_orphans()["orphans"]
    if not orphans:
        console.print("[dim]Index is in sync with disk — nothing to do.[/]")
        return

    console.print(f"Found [yellow]{len(orphans)}[/] unindexed skill(s) on disk:\n")
    for name in orphans:
        console.print(f"  [dim]•[/] {name}")
    console.print()

    result = core.sync_skills()
    for s in result["skills"]:
        console.print(f"  [green]✓[/] indexed: {s['name']} (v{s['version']})")
    console.print(f"\n[green]{result['added']} skill(s) added to index.[/]")


# ── setup ────────────────────────────────────────────────────────────────────

@app.command()
def setup():
    """One-shot agent linkage — create symlinks & config for all detected agents."""
    console.print("[bold]Setting up agent linkages...[/]\n")
    results = core.setup_agents()
    console.print(_agent_table(results))
    console.print()

    linked = sum(1 for r in results if r.get("status") == "linked")
    if linked:
        console.print(f"[green]{linked} agent(s) linked successfully.[/]")
        console.print(f"[dim]All skills in {MYSKILL_DIR}/ are now shared.[/]")
    else:
        console.print("[yellow]No agents were linked. Check the status above.[/]")


# ── status ───────────────────────────────────────────────────────────────────

@app.command()
def status():
    """Show agent skill linkage status."""
    results = core.agent_status()
    console.print(_agent_table(results))


# ── help ─────────────────────────────────────────────────────────────────────

@app.command(name="help")
def help_cmd():
    """Show usage examples and quick start."""
    console.print(Panel.fit(
        "[bold]myskills[/] — AI Agent Skill manager\n"
        "install once, share everywhere via [cyan]~/.myskills/[/]\n",
        border_style="bold",
    ))
    console.print("[bold]Quick Start[/]\n")
    console.print("  [bold cyan]myskills setup[/]          One-shot: detect agents & create linkages")
    console.print("  [bold cyan]myskills status[/]         Check agent linkage status")
    console.print("  [bold cyan]myskills install[/] <src>  Install skills from URL, repo, or domain\n")
    console.print("[bold]Source Formats[/]\n")
    console.print("  [dim]https://.../SKILL.md[/]    Direct URL")
    console.print("  [dim]owner/repo[/]              GitHub repository")
    console.print("  [dim]example.com[/]             Well-known discovery\n")
    console.print("[bold]Examples[/]\n")
    console.print("  myskills install apifox.com")
    console.print("  myskills install vercel-labs/agent-skills")
    console.print("  myskills install https://example.com/skills/my-skill/SKILL.md")
    console.print("  myskills list")
    console.print("  myskills search docker")
    console.print("  myskills update")
    console.print("  myskills remove old-skill\n")
    console.print("[bold]Storage[/]\n")
    console.print(f"  All skills live in [cyan]{MYSKILL_DIR}/[/]")
    console.print("  Agents reference via symlink or config — no duplication.\n")

# ── __main__ ─────────────────────────────────────────────────────────────────

def main():
    app()


if __name__ == "__main__":
    main()
