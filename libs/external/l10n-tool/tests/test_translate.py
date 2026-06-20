#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit tests for l10n-tool translate module
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class MockTranslator:
    """Mock for GoogleTranslator"""
    def __init__(self, source="zh", target="en"):
        self.source = source
        self.target = target

    def translate(self, text):
        return f"[translated]{text}[/translated]"


@pytest.fixture(autouse=True)
def mock_google_translator():
    """Mock deep_translator so tests don't need network access."""
    mock_module = MagicMock()
    mock_module.GoogleTranslator = MockTranslator
    with patch.dict(sys.modules, {"deep_translator": mock_module}):
        yield


class TestTranslateBlocks:
    def _import_translate_blocks(self):
        if "translate" in sys.modules:
            del sys.modules["translate"]
        from translate import translate_blocks
        return translate_blocks

    def test_plain_text(self):
        translate_blocks = self._import_translate_blocks()
        lines = ["hello world", "second line"]
        result = translate_blocks(lines, "zh", "en")
        combined = "\n".join(result)
        assert "[translated]" in combined
        assert "hello world" in combined
        assert "second line" in combined

    def test_code_block_preserved(self):
        translate_blocks = self._import_translate_blocks()
        lines = [
            "intro text",
            "```python",
            "x = 1",
            "y = 2",
            "```",
            "after code",
        ]
        result = translate_blocks(lines, "zh", "en")
        assert "```python" in result
        assert "x = 1" in result
        assert "y = 2" in result
        assert "```" in result

    def test_empty_lines_preserved(self):
        translate_blocks = self._import_translate_blocks()
        lines = ["paragraph one", "", "paragraph two"]
        result = translate_blocks(lines, "zh", "en")
        assert "" in result

    def test_multiple_code_blocks(self):
        translate_blocks = self._import_translate_blocks()
        lines = [
            "text before",
            "```",
            "code1",
            "```",
            "text between",
            "```",
            "code2",
            "```",
            "text after",
        ]
        result = translate_blocks(lines, "zh", "en")
        assert "code1" in result
        assert "code2" in result

    def test_empty_input(self):
        translate_blocks = self._import_translate_blocks()
        result = translate_blocks([], "zh", "en")
        assert result == []

    def test_only_code_block(self):
        translate_blocks = self._import_translate_blocks()
        lines = ["```", "code only", "```"]
        result = translate_blocks(lines, "zh", "en")
        assert "```" in result
        assert "code only" in result


class TestBulkTranslateBlocks:
    def test_preserves_code_blocks(self):
        if "bulk_translate" in sys.modules:
            del sys.modules["bulk_translate"]
        from bulk_translate import translate_blocks as bulk_translate_blocks

        translator = MockTranslator(source="zh-CN", target="en")
        text = "hello\n```\ncode\n```\nworld"
        result = bulk_translate_blocks(text, translator)
        assert "code" in result
        assert "```" in result

    def test_empty_text(self):
        if "bulk_translate" in sys.modules:
            del sys.modules["bulk_translate"]
        from bulk_translate import translate_blocks as bulk_translate_blocks

        translator = MockTranslator(source="zh-CN", target="en")
        result = bulk_translate_blocks("", translator)
        assert result == ""

    def test_only_empty_lines(self):
        if "bulk_translate" in sys.modules:
            del sys.modules["bulk_translate"]
        from bulk_translate import translate_blocks as bulk_translate_blocks

        translator = MockTranslator(source="zh-CN", target="en")
        result = bulk_translate_blocks("\n\n\n", translator)
        assert "\n" in result or result == "\n\n\n"
