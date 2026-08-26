"""CLI entry point — Click subcommands wired to core logic."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import click
from rich.panel import Panel

from automation.utils import console, err_console, setup_logging

logger = logging.getLogger("automation.cli")


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging.")
def main(verbose: bool) -> None:
    """Task Automation CLI — organize files, extract emails, scrape pages."""
    level = logging.DEBUG if verbose else logging.INFO
    setup_logging(level)


# ── organize-files ────────────────────────────────────────────────────────


@main.command("organize-files")
@click.argument("path", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--config", "config_path", type=click.Path(exists=True, path_type=Path), default=None,
              help="Custom JSON config mapping categories to extensions.")
@click.option("--dry-run", is_flag=True, help="Preview moves without touching files.")
def organize_files_cmd(path: Path, config_path: Path | None, dry_run: bool) -> None:
    """Organize files in PATH into category sub-folders."""
    from automation.file_organizer import OrganizeResult, organize
    from rich.table import Table

    try:
        result: OrganizeResult = organize(path, config_path, dry_run=dry_run)
    except NotADirectoryError as exc:
        err_console.print(f"[bold red]Error:[/bold red] {exc}")
        sys.exit(1)
    except FileNotFoundError as exc:
        err_console.print(f"[bold red]Error:[/bold red] {exc}")
        sys.exit(1)

    if dry_run:
        console.print("[bold yellow]DRY RUN — no files were moved.[/bold yellow]\n")

    table = Table(title="File Organization Summary", show_lines=True)
    table.add_column("Source", style="dim")
    table.add_column("Destination", style="cyan")
    table.add_column("Category", style="green")

    for rec in result.moved:
        table.add_row(str(rec.source.name), str(rec.dest), rec.category)

    console.print(table)
    console.print(f"\n[bold green]Files moved:[/bold green] {len(result.moved)}")
    if result.errors:
        console.print(f"[bold red]Errors:[/bold red] {len(result.errors)}")
        for e in result.errors:
            console.print(f"  [red]• {e}[/red]")


# ── extract-emails ────────────────────────────────────────────────────────


@main.command("extract-emails")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option("--output", "-o", type=click.Path(path_type=Path), default=None,
              help="Write sorted emails to this file.")
def extract_emails_cmd(path: Path, output: Path | None) -> None:
    """Extract unique emails from a FILE or all text files under a FOLDER."""
    from automation.email_extractor import (
        build_email_table,
        extract_emails_from_file,
        extract_emails_from_folder,
        sorted_email_list,
    )

    try:
        if path.is_file():
            emails = extract_emails_from_file(path)
        else:
            emails = extract_emails_from_folder(path)
    except (FileNotFoundError, NotADirectoryError, PermissionError) as exc:
        err_console.print(f"[bold red]Error:[/bold red] {exc}")
        sys.exit(1)

    if not emails:
        console.print("[bold yellow]No emails found.[/bold yellow]")
        return

    table = build_email_table(emails)
    console.print(table)

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        with open(output, "w", encoding="utf-8") as fh:
            for addr in sorted_email_list(emails):
                fh.write(addr + "\n")
        console.print(f"\n[bold green]Wrote {len(emails)} emails to {output}[/bold green]")


# ── scrape-title ──────────────────────────────────────────────────────────


@main.command("scrape-title")
@click.argument("url")
@click.option("--history", type=click.Path(path_type=Path), default=None,
              help="Path to the JSONL history log file.")
def scrape_title_cmd(url: str, history: Path | None) -> None:
    """Fetch a URL and display its title + meta description."""
    from automation.web_scraper import append_to_history, scrape_page

    try:
        result = scrape_page(url)
    except Exception as exc:
        err_console.print(
            Panel(
                f"[bold red]Scrape failed:[/bold red] {exc}",
                title="Error",
                border_style="red",
            )
        )
        sys.exit(1)

    panel = Panel(
        f"[bold]{result['title']}[/bold]\n\n{result['description']}\n\n[dim]{result['fetched_at']}[/dim]",
        title=result["url"],
        border_style="bright_blue",
    )
    console.print(panel)

    log_path = append_to_history(result, history)
    console.print(f"[dim]Appended to {log_path}[/dim]")


if __name__ == "__main__":
    main()
