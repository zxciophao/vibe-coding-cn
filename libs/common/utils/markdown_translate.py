#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
markdown_translate.py

Shared Markdown-aware translation helper used by l10n-tool scripts.
Preserves code blocks (```) intact while translating prose paragraphs.
"""
from __future__ import annotations

from typing import Callable, List


def translate_blocks(lines: List[str], translate_fn: Callable[[str], str]) -> List[str]:
    """Translate text lines while preserving fenced code blocks.

    Parameters
    ----------
    lines:
        Source text split into lines.
    translate_fn:
        A callable that accepts a text chunk (str) and returns translated text.
        It may raise on failure; callers should handle exceptions.

    Returns
    -------
    List of translated lines (code blocks passed through unchanged).
    """
    translated: List[str] = []
    in_code = False
    buffer: List[str] = []

    def flush_buffer():
        if not buffer:
            return
        text = "\n".join(buffer)
        result = translate_fn(text)
        translated.extend(result.split("\n"))
        buffer.clear()

    for line in lines:
        if line.strip().startswith("```"):
            flush_buffer()
            in_code = not in_code
            translated.append(line)
            continue
        if in_code:
            translated.append(line)
            continue
        if not line.strip():
            flush_buffer()
            translated.append(line)
            continue
        buffer.append(line)

    flush_buffer()
    return translated
