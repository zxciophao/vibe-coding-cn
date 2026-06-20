#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit tests for chat-vault storage module
"""
import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))


@pytest.fixture
def storage(tmp_path):
    """Create a ChatStorage instance with a temp database."""
    # Avoid importing tiktoken at module level (might not be installed)
    try:
        from storage import ChatStorage
    except ImportError:
        pytest.skip("tiktoken not installed")
    db_path = str(tmp_path / "test.db")
    return ChatStorage(db_path)


class TestChatStorageInit:
    def test_creates_db_file(self, storage, tmp_path):
        assert os.path.exists(str(tmp_path / "test.db"))

    def test_schema_version_set(self, storage):
        meta = storage.get_total_meta()
        assert meta["schema_version"] == 5


class TestChatStorageMeta:
    def test_update_total_meta(self, storage):
        storage.update_total_meta(sessions=10, messages=50, tokens=1000)
        meta = storage.get_total_meta()
        assert meta["total_sessions"] == 10
        assert meta["total_messages"] == 50

    def test_update_cli_meta(self, storage):
        storage.update_cli_meta("codex", "/path/to/codex", sessions=5, messages=20, tokens=500)
        # Verify by reading meta table directly
        val = storage._get_meta("meta_codex", "sessions")
        assert val == "5"


class TestChatStorageUpsert:
    def test_upsert_and_get_session(self, storage):
        messages = [
            {"time": "2025-01-01T00:00:00Z", "role": "user", "content": "hello"},
            {"time": "2025-01-01T00:00:01Z", "role": "ai", "content": "hi there"},
        ]
        storage.upsert_session(
            session_id="test-123",
            source="codex",
            file_path="/tmp/test/session.jsonl",
            cwd="/home/user",
            messages=messages,
            file_mtime=1000,
            start_time="2025-01-01T00:00:00Z",
        )
        session = storage.get_session("/tmp/test/session.jsonl")
        assert session is not None
        assert session["session_id"] == "test-123"
        assert session["source"] == "codex"
        assert len(session["messages"]) == 2

    def test_upsert_updates_existing(self, storage):
        messages1 = [{"time": "t1", "role": "user", "content": "first"}]
        messages2 = [
            {"time": "t1", "role": "user", "content": "first"},
            {"time": "t2", "role": "ai", "content": "second"},
        ]
        storage.upsert_session("s1", "codex", "/tmp/test/p1.jsonl", "/cwd", messages1, 100)
        storage.upsert_session("s1", "codex", "/tmp/test/p1.jsonl", "/cwd", messages2, 200)

        session = storage.get_session("/tmp/test/p1.jsonl")
        assert len(session["messages"]) == 2

    def test_get_file_mtime(self, storage):
        storage.upsert_session("s1", "codex", "/tmp/test/p1.jsonl", "/cwd", [], 999)
        assert storage.get_file_mtime("/tmp/test/p1.jsonl") == 999
        assert storage.get_file_mtime("nonexistent") == 0


class TestChatStorageStats:
    def test_get_cli_stats(self, storage):
        msgs = [{"time": "t", "role": "user", "content": "test"}]
        storage.upsert_session("s1", "codex", "codex:/p1", "/cwd", msgs, 100)
        storage.upsert_session("s2", "codex", "codex:/p2", "/cwd", msgs, 200)
        storage.upsert_session("s3", "gemini", "gemini:/p3", "/cwd", msgs, 300)

        stats = storage.get_cli_stats("codex")
        assert stats["sessions"] == 2
        assert stats["messages"] == 2

        stats = storage.get_cli_stats("gemini")
        assert stats["sessions"] == 1

    def test_get_total_stats(self, storage):
        msgs = [{"time": "t", "role": "user", "content": "test"}]
        storage.upsert_session("s1", "codex", "codex:/p1", "/cwd", msgs, 100)
        storage.upsert_session("s2", "gemini", "gemini:/p2", "/cwd", msgs, 200)

        stats = storage.get_total_stats()
        assert stats["sessions"] == 2
        assert stats["messages"] == 2


class TestChatStorageSearch:
    def test_search_by_keyword(self, storage):
        msgs = [{"time": "t", "role": "user", "content": "hello world"}]
        storage.upsert_session("s1", "codex", "codex:/p1", "/cwd", msgs, 100)

        results = storage.search("hello")
        assert len(results) == 1
        assert results[0]["session_id"] == "s1"

    def test_search_no_match(self, storage):
        msgs = [{"time": "t", "role": "user", "content": "hello"}]
        storage.upsert_session("s1", "codex", "codex:/p1", "/cwd", msgs, 100)
        results = storage.search("nonexistent_keyword_xyz")
        assert results == []

    def test_search_filter_by_source(self, storage):
        msgs = [{"time": "t", "role": "user", "content": "same content"}]
        storage.upsert_session("s1", "codex", "codex:/p1", "/cwd", msgs, 100)
        storage.upsert_session("s2", "gemini", "gemini:/p2", "/cwd", msgs, 200)

        results = storage.search("same content", source="codex")
        assert len(results) == 1
        assert results[0]["source"] == "codex"


class TestChatStorageListSessions:
    def test_list_all(self, storage):
        msgs = [{"time": "2025-01-01", "role": "user", "content": "x"}]
        storage.upsert_session("s1", "codex", "codex:/p1", "/cwd", msgs, 100, "2025-01-01")
        storage.upsert_session("s2", "gemini", "gemini:/p2", "/cwd", msgs, 200, "2025-01-02")

        sessions = storage.list_sessions()
        assert len(sessions) == 2

    def test_list_by_source(self, storage):
        msgs = [{"time": "t", "role": "user", "content": "x"}]
        storage.upsert_session("s1", "codex", "codex:/p1", "/cwd", msgs, 100)
        storage.upsert_session("s2", "gemini", "gemini:/p2", "/cwd", msgs, 200)

        sessions = storage.list_sessions(source="codex")
        assert len(sessions) == 1
        assert sessions[0]["source"] == "codex"


class TestChatStorageExport:
    def test_export_json(self, storage, tmp_path):
        msgs = [{"time": "t", "role": "user", "content": "test"}]
        storage.upsert_session("s1", "codex", "codex:/p1", "/cwd", msgs, 100)

        out = str(tmp_path / "export.json")
        count = storage.export_json(out)
        assert count == 1

        with open(out, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data) == 1
        assert data[0]["session_id"] == "s1"

    def test_export_csv(self, storage, tmp_path):
        msgs = [
            {"time": "t1", "role": "user", "content": "hello"},
            {"time": "t2", "role": "ai", "content": "world"},
        ]
        storage.upsert_session("s1", "codex", "codex:/p1", "/cwd", msgs, 100)

        out = str(tmp_path / "export.csv")
        count = storage.export_csv(out)
        assert count == 2
