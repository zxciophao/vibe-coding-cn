#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit tests for chat-vault parsers
"""
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from parsers.base import BaseParser, SessionData
from parsers.codex import CodexParser
from parsers.claude import ClaudeParser


class TestSessionData:
    def test_default_fields(self):
        s = SessionData(session_id="id1", source="codex", file_path="/tmp/f.jsonl")
        assert s.session_id == "id1"
        assert s.source == "codex"
        assert s.file_path == "/tmp/f.jsonl"
        assert s.messages == []
        assert s.cwd is None
        assert s.start_time is None
        assert s.file_mtime == 0

    def test_messages_independent(self):
        s1 = SessionData(session_id="a", source="x", file_path="p1")
        s2 = SessionData(session_id="b", source="y", file_path="p2")
        s1.messages.append({"role": "user", "content": "hi"})
        assert s2.messages == []


class TestCodexParser:
    def test_find_files_empty(self, tmp_path):
        parser = CodexParser()
        assert parser.find_files([str(tmp_path)]) == []

    def test_find_files_discovers_jsonl(self, tmp_path):
        (tmp_path / "session-abc.jsonl").write_text("")
        (tmp_path / "other.txt").write_text("")
        parser = CodexParser()
        files = parser.find_files([str(tmp_path)])
        assert len(files) == 1
        assert files[0].endswith(".jsonl")

    def test_find_files_ignores_history_jsonl(self, tmp_path):
        (tmp_path / "history.jsonl").write_text("")
        (tmp_path / "session.jsonl").write_text("")
        parser = CodexParser()
        files = parser.find_files([str(tmp_path)])
        assert len(files) == 1
        assert "history.jsonl" not in files[0]

    def test_find_files_nonexistent_path(self):
        parser = CodexParser()
        files = parser.find_files(["/nonexistent/path/xyz"])
        assert files == []

    def test_extract_id_uuid(self):
        parser = CodexParser()
        filepath = "/path/to/12345678-1234-5678-9abc-def012345678.jsonl"
        assert parser._extract_id(filepath) == "12345678-1234-5678-9abc-def012345678"

    def test_extract_id_fallback(self):
        parser = CodexParser()
        filepath = "/path/to/my_session.jsonl"
        assert parser._extract_id(filepath) == "my_session"

    def test_parse_file_empty(self, tmp_path):
        f = tmp_path / "empty.jsonl"
        f.write_text("")
        parser = CodexParser()
        session = parser.parse_file(str(f))
        assert session.messages == []

    def test_parse_file_session_meta(self, tmp_path):
        data = {"type": "session_meta", "payload": {"id": "sess-001", "cwd": "/home/user/project"}, "timestamp": "2025-01-01T00:00:00Z"}
        f = tmp_path / "test.jsonl"
        f.write_text(json.dumps(data) + "\n")
        parser = CodexParser()
        session = parser.parse_file(str(f))
        assert session.session_id == "sess-001"
        assert session.cwd == "/home/user/project"

    def test_parse_file_messages(self, tmp_path):
        lines = [
            json.dumps({"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "hello"}]}, "timestamp": "t1"}),
            json.dumps({"type": "response_item", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "hi back"}]}, "timestamp": "t2"}),
        ]
        f = tmp_path / "test.jsonl"
        f.write_text("\n".join(lines) + "\n")
        parser = CodexParser()
        session = parser.parse_file(str(f))
        assert len(session.messages) == 2
        assert session.messages[0]["role"] == "user"
        assert session.messages[0]["content"] == "hello"
        assert session.messages[1]["role"] == "ai"
        assert session.messages[1]["content"] == "hi back"

    def test_parse_file_skips_non_message(self, tmp_path):
        lines = [
            json.dumps({"type": "response_item", "payload": {"type": "function_call"}, "timestamp": "t1"}),
            json.dumps({"type": "other_event", "payload": {}}),
        ]
        f = tmp_path / "test.jsonl"
        f.write_text("\n".join(lines) + "\n")
        parser = CodexParser()
        session = parser.parse_file(str(f))
        assert session.messages == []


class TestClaudeParser:
    def test_find_files_with_history(self, tmp_path):
        (tmp_path / "history.jsonl").write_text("")
        parser = ClaudeParser()
        files = parser.find_files([str(tmp_path)])
        assert len(files) == 1

    def test_find_files_no_history(self, tmp_path):
        (tmp_path / "other.jsonl").write_text("")
        parser = ClaudeParser()
        files = parser.find_files([str(tmp_path)])
        assert files == []

    def test_parse_file_groups_by_project(self, tmp_path):
        lines = [
            json.dumps({"display": "hello", "project": "proj-a", "timestamp": 1704067200000}),
            json.dumps({"display": "world", "project": "proj-b", "timestamp": 1704067201000}),
            json.dumps({"display": "again", "project": "proj-a", "timestamp": 1704067202000}),
        ]
        f = tmp_path / "history.jsonl"
        f.write_text("\n".join(lines) + "\n")
        parser = ClaudeParser()
        sessions = parser.parse_file(str(f))
        assert len(sessions) == 2

        proj_a = next(s for s in sessions if s.cwd == "proj-a")
        assert len(proj_a.messages) == 2
        assert proj_a.messages[0]["content"] == "hello"

    def test_parse_file_skips_empty_display(self, tmp_path):
        lines = [
            json.dumps({"display": "", "project": "p1", "timestamp": 1000}),
            json.dumps({"display": "valid", "project": "p1", "timestamp": 2000}),
        ]
        f = tmp_path / "history.jsonl"
        f.write_text("\n".join(lines) + "\n")
        parser = ClaudeParser()
        sessions = parser.parse_file(str(f))
        assert len(sessions) == 1
        assert len(sessions[0].messages) == 1
