#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit tests for chat-vault config module
"""
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from config import convert_wsl_path, normalize_path, get_paths


class TestConvertWslPath:
    def test_standard_wsl_path(self):
        path = r"\\wsl.localhost\Ubuntu\home\user\file.txt"
        result = convert_wsl_path(path)
        assert result == "/home/user/file.txt"

    def test_wsl_dollar_path(self):
        path = r"\\wsl$\Ubuntu\home\user\file.txt"
        result = convert_wsl_path(path)
        assert result == "/home/user/file.txt"

    def test_non_wsl_path_unchanged(self):
        path = "/home/user/file.txt"
        result = convert_wsl_path(path)
        assert result == path

    def test_windows_path_unchanged(self):
        path = r"C:\Users\test\file.txt"
        result = convert_wsl_path(path)
        assert result == path

    def test_empty_string(self):
        assert convert_wsl_path("") == ""


class TestNormalizePath:
    def test_strips_whitespace(self):
        result = normalize_path("  /home/user  ")
        assert not result.startswith(" ")
        assert not result.endswith(" ")

    def test_expands_tilde(self):
        result = normalize_path("~/test")
        assert "~" not in result
        assert result.endswith("/test") or result.endswith("\\test")

    def test_wsl_conversion_applied(self):
        path = r"\\wsl.localhost\Ubuntu\home\user"
        result = normalize_path(path)
        assert result == "/home/user"


class TestGetPaths:
    @patch.dict(os.environ, {"TEST_PATHS": "/path/a,/path/b,/path/c"})
    def test_splits_comma_separated(self):
        result = get_paths("TEST_PATHS")
        assert len(result) == 3

    @patch.dict(os.environ, {"TEST_PATHS": ""})
    def test_empty_env_var(self):
        result = get_paths("TEST_PATHS")
        assert result == []

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_env_var(self):
        result = get_paths("NONEXISTENT_VAR")
        assert result == []

    @patch.dict(os.environ, {"TEST_PATHS": " /path/a , /path/b "})
    def test_strips_whitespace_in_paths(self):
        result = get_paths("TEST_PATHS")
        assert len(result) == 2
        for p in result:
            assert not p.startswith(" ")
            assert not p.endswith(" ")
