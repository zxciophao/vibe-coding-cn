#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
prompt_fs.py

Filesystem utilities for the prompt-library ecosystem:
- Detecting prompt doc directories
- Listing Excel source files
- Converting docs directories to JSONL
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple


def has_prompt_files(directory: Path) -> bool:
    """Check if a directory contains prompt files matching ``(r,c)_*.md``."""
    if not directory.exists():
        return False
    for file_path in directory.rglob("*.md"):
        name = file_path.name
        if name.startswith("(") and ")_" in name:
            return True
    return False


def list_excel_files(excel_dir: Path) -> List[Path]:
    """Return .xlsx files under *excel_dir* sorted by modification time."""
    if not excel_dir.exists():
        return []
    return sorted(
        [p for p in excel_dir.iterdir() if p.is_file() and p.suffix.lower() == ".xlsx"],
        key=lambda p: p.stat().st_mtime,
    )


def parse_category_dir(dir_name: str) -> Tuple[int, str]:
    """Parse ``(N)_category_name`` folder naming convention.

    Returns (category_id, category_name). Falls back to (0, dir_name).
    """
    m = re.match(r"\((\d+)\)_(.+)", dir_name)
    if m:
        return int(m.group(1)), m.group(2)
    return 0, dir_name


def parse_prompt_filename(filename: str) -> Tuple[int, int, str] | None:
    """Parse ``(row,col)_title.md`` filename.

    Returns (row, col, title) or None if the name doesn't match.
    """
    m = re.match(r"\((\d+),(\d+)\)_(.+)\.md", filename)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), m.group(3)


def docs_to_jsonl_records(docs_path: Path) -> List[Dict]:
    """Convert a prompt docs directory to a list of JSONL record dicts.

    Scans ``docs_path/prompts/(N)_category/(r,c)_title.md`` structure.
    """
    prompts_dir = docs_path / "prompts"
    if not prompts_dir.exists():
        return []

    records: List[Dict] = []
    for category_dir in sorted(prompts_dir.iterdir()):
        if not category_dir.is_dir():
            continue

        cat_id, cat_name = parse_category_dir(category_dir.name)

        for md_file in sorted(category_dir.glob("*.md")):
            if md_file.name == "index.md":
                continue

            parsed = parse_prompt_filename(md_file.name)
            if not parsed:
                continue

            row, col, title = parsed
            content = md_file.read_text(encoding="utf-8")

            records.append({
                "category_id": cat_id,
                "category": cat_name,
                "row": row,
                "col": col,
                "title": title[:80],
                "content": content,
            })

    return records
