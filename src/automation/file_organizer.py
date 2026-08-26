"""File organizer — recursive scan, configurable extension→folder mapping,
collision-safe renaming, and Rich summary output."""

from __future__ import annotations

import importlib.resources
import json
import logging
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

logger = logging.getLogger("automation.file_organizer")


def _load_default_config() -> Dict[str, List[str]]:
    """Load the bundled default_config.json via importlib.resources."""
    ref = importlib.resources.files("automation").joinpath("default_config.json")
    with importlib.resources.as_file(ref) as path:
        data = json.loads(path.read_text(encoding="utf-8"))
    logger.debug("Loaded default config with %d categories", len(data))
    return data


def load_config(custom_path: Optional[Path] = None) -> Dict[str, List[str]]:
    """Return extension→folder mapping. Falls back to bundled default."""
    if custom_path is not None:
        if not custom_path.is_file():
            raise FileNotFoundError(f"Config file not found: {custom_path}")
        with open(custom_path, "r", encoding="utf-8") as fh:
            data = json.loads(fh.read())
        logger.info("Loaded custom config from %s", custom_path)
        return data
    return _load_default_config()


def _invert_config(config: Dict[str, List[str]]) -> Dict[str, str]:
    """Map every extension (lower, with dot) to its folder name."""
    mapping: Dict[str, str] = {}
    for folder, exts in config.items():
        for ext in exts:
            mapping[ext.lower()] = folder
    return mapping


@dataclass
class MoveRecord:
    source: Path
    dest: Path
    category: str


@dataclass
class OrganizeResult:
    moved: List[MoveRecord] = field(default_factory=list)
    skipped: int = 0
    errors: List[str] = field(default_factory=list)


def _collision_safe_dest(dest_dir: Path, filename: str) -> Path:
    """Return a non-colliding destination path inside *dest_dir*."""
    target = dest_dir / filename
    if not target.exists():
        return target
    stem = target.stem
    suffix = target.suffix
    counter = 1
    while target.exists():
        target = dest_dir / f"{stem}_{counter}{suffix}"
        counter += 1
    return target


def organize(
    root: Path,
    custom_config: Optional[Path] = None,
    *,
    dry_run: bool = False,
) -> OrganizeResult:
    """Scan *root* recursively and move files into category sub-folders.

    Returns an :class:`OrganizeResult` with full details.
    """
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    config = load_config(custom_config)
    ext_map = _invert_config(config)
    result = OrganizeResult()

    all_files: List[Path] = []
    category_names = {name for name in config}
    for dirpath, dirnames, filenames in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        top_parts = rel.split(os.sep)[0] if rel != "." else None
        if top_parts in category_names:
            continue
        for fn in filenames:
            all_files.append(Path(dirpath) / fn)

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        console=None,
        transient=True,
    ) as progress:
        task = progress.add_task("Organizing files", total=len(all_files))
        for fpath in all_files:
            ext = fpath.suffix.lower()
            category = ext_map.get(ext, "Other")
            dest_dir = root / category
            dest_path = _collision_safe_dest(dest_dir, fpath.name)

            if dry_run:
                result.moved.append(MoveRecord(source=fpath, dest=dest_path, category=category))
                progress.advance(task)
                continue

            try:
                dest_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(fpath), str(dest_path))
                result.moved.append(MoveRecord(source=fpath, dest=dest_path, category=category))
                logger.info("Moved %s → %s", fpath, dest_path)
            except (PermissionError, OSError) as exc:
                msg = f"Error moving {fpath}: {exc}"
                result.errors.append(msg)
                logger.error(msg)

            progress.advance(task)

    return result
