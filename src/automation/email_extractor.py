"""Email extractor — robust regex, file/folder scanning, dedup, sorted output."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import List, Optional, Set

from rich.table import Table

logger = logging.getLogger("automation.email_extractor")

_EMAIL_RE = re.compile(
    r"[a-zA-Z0-9._%+\-!#$&'*/=?^`{|}~]+"
    r"@"
    r"(?:[a-zA-Z0-9\-]+\.)+"
    r"[a-zA-Z]{2,}"
)


def extract_emails_from_text(text: str) -> Set[str]:
    """Return deduplicated emails found in *text*."""
    emails = {e.lower() for e in _EMAIL_RE.findall(text)}
    logger.debug("Found %d unique emails in text block", len(emails))
    return emails


def extract_emails_from_file(path: Path) -> Set[str]:
    """Read *path* (text) and extract unique emails."""
    if not path.is_file():
        raise FileNotFoundError(f"Not a file: {path}")
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except PermissionError as exc:
        logger.error("Permission denied: %s", path)
        raise PermissionError(f"Cannot read {path}: {exc}") from exc
    return extract_emails_from_text(text)


def extract_emails_from_folder(
    folder: Path, extensions: Optional[List[str]] = None
) -> Set[str]:
    """Recursively scan *folder* for text files and extract emails."""
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a directory: {folder}")

    if extensions is None:
        extensions = [".txt", ".log", ".csv", ".md", ".html", ".json", ".xml", ".py"]

    all_emails: Set[str] = set()
    for fpath in folder.rglob("*"):
        if fpath.is_file() and fpath.suffix.lower() in extensions:
            try:
                all_emails |= extract_emails_from_file(fpath)
            except (PermissionError, FileNotFoundError) as exc:
                logger.warning("Skipping %s: %s", fpath, exc)
    return all_emails


def sorted_email_list(emails: Set[str]) -> List[str]:
    return sorted(emails)


def build_email_table(emails: Set[str], title: str = "Extracted Emails") -> Table:
    """Build a Rich Table with email list and count."""
    table = Table(title=title, show_lines=True)
    table.add_column("#", justify="right", style="dim")
    table.add_column("Email", style="cyan")
    for idx, addr in enumerate(sorted(emails), 1):
        table.add_row(str(idx), addr)
    table.add_section()
    table.add_row("", f"[bold green]Total: {len(emails)}[/bold green]")
    return table
