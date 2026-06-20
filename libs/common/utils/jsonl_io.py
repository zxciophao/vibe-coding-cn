#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
jsonl_io.py

JSONL read/write utilities shared across prompt-library scripts.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List


def read_jsonl(path: Path) -> List[Dict]:
    """Read a JSONL file, skip blank lines, return list of dicts."""
    records: List[Dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    return records


def write_jsonl(records: List[Dict], path: Path) -> None:
    """Write a list of dicts as JSONL (one JSON object per line)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
