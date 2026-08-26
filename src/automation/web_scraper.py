"""Web scraper — requests + BeautifulSoup, title + meta description,
timeout/exception handling, timestamped history log."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger("automation.web_scraper")

_DEFAULT_HISTORY = Path(".scrape_history.jsonl")


def scrape_page(url: str, *, timeout: int = 15) -> Dict[str, Any]:
    """Fetch *url* and return ``{url, title, description, fetched_at}``."""
    logger.info("Fetching %s (timeout=%ds)", url, timeout)
    try:
        resp = requests.get(url, timeout=timeout, headers={
            "User-Agent": "TaskAutomation/1.0 (CLI scraper)"
        })
        resp.raise_for_status()
    except requests.ConnectionError as exc:
        logger.error("Connection error for %s: %s", url, exc)
        raise requests.ConnectionError(f"Connection error: {exc}") from exc
    except requests.Timeout as exc:
        logger.error("Timeout for %s: %s", url, exc)
        raise requests.Timeout(f"Request timed out after {timeout}s") from exc
    except requests.RequestException as exc:
        logger.error("Request failed for %s: %s", url, exc)
        raise requests.RequestException(f"Request failed: {exc}") from exc

    soup = BeautifulSoup(resp.text, "html.parser")

    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else "(no title)"

    desc_tag = soup.find("meta", attrs={"name": "description"})
    description = ""
    if desc_tag and desc_tag.get("content"):
        description = desc_tag["content"]
    else:
        og_desc = soup.find("meta", attrs={"property": "og:description"})
        if og_desc and og_desc.get("content"):
            description = og_desc["content"]

    result: Dict[str, Any] = {
        "url": url,
        "title": title,
        "description": description or "(no description)",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }
    logger.info("Scraped title: %s", title)
    return result


def append_to_history(
    result: Dict[str, Any], history_path: Optional[Path] = None
) -> Path:
    """Append *result* as a JSON line to the scrape history file. Returns the path."""
    path = history_path or _DEFAULT_HISTORY
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(result) + "\n")
    logger.debug("Appended scrape result to %s", path)
    return path
