#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
prompts-library main.py unit tests
"""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from main import (
    Candidate,
    build_candidates,
    get_repo_root,
    has_prompt_files,
    list_doc_sets,
    list_excel_files,
    list_jsonl_files,
    run_docs_to_jsonl,
    run_jsonl_to_excel,
)


class TestGetRepoRoot:
    def test_returns_path(self):
        root = get_repo_root()
        assert isinstance(root, Path)
        assert root.exists()

    def test_contains_main_py(self):
        root = get_repo_root()
        assert (root / "main.py").exists()


class TestListExcelFiles:
    def test_empty_dir(self, tmp_path):
        assert list_excel_files(tmp_path) == []

    def test_nonexistent_dir(self, tmp_path):
        assert list_excel_files(tmp_path / "no_such_dir") == []

    def test_finds_xlsx_files(self, tmp_path):
        (tmp_path / "a.xlsx").write_text("")
        (tmp_path / "b.xlsx").write_text("")
        (tmp_path / "c.txt").write_text("")
        result = list_excel_files(tmp_path)
        assert len(result) == 2
        assert all(p.suffix == ".xlsx" for p in result)

    def test_ignores_non_xlsx(self, tmp_path):
        (tmp_path / "data.csv").write_text("")
        (tmp_path / "readme.md").write_text("")
        assert list_excel_files(tmp_path) == []

    def test_ignores_directories(self, tmp_path):
        (tmp_path / "subdir.xlsx").mkdir()
        assert list_excel_files(tmp_path) == []


class TestHasPromptFiles:
    def test_nonexistent_directory(self, tmp_path):
        assert has_prompt_files(tmp_path / "no_such") is False

    def test_empty_directory(self, tmp_path):
        assert has_prompt_files(tmp_path) is False

    def test_with_prompt_file(self, tmp_path):
        sub = tmp_path / "category"
        sub.mkdir()
        (sub / "(1,1)_test_prompt.md").write_text("content")
        assert has_prompt_files(tmp_path) is True

    def test_without_prompt_file(self, tmp_path):
        sub = tmp_path / "category"
        sub.mkdir()
        (sub / "regular_file.md").write_text("content")
        assert has_prompt_files(tmp_path) is False

    def test_nested_prompt_file(self, tmp_path):
        deep = tmp_path / "a" / "b"
        deep.mkdir(parents=True)
        (deep / "(2,3)_deep_prompt.md").write_text("content")
        assert has_prompt_files(tmp_path) is True


class TestListDocSets:
    def test_nonexistent_dir(self, tmp_path):
        assert list_doc_sets(tmp_path / "no_such") == []

    def test_empty_dir(self, tmp_path):
        assert list_doc_sets(tmp_path) == []

    def test_detects_doc_set_in_root(self, tmp_path):
        sub = tmp_path / "cat"
        sub.mkdir()
        (sub / "(1,1)_test.md").write_text("x")
        result = list_doc_sets(tmp_path)
        assert tmp_path in result

    def test_detects_child_doc_sets(self, tmp_path):
        child = tmp_path / "docs_2025"
        child.mkdir()
        sub = child / "cat"
        sub.mkdir()
        (sub / "(1,1)_test.md").write_text("x")
        result = list_doc_sets(tmp_path)
        assert child in result


class TestListJsonlFiles:
    def test_nonexistent_dir(self, tmp_path):
        assert list_jsonl_files(tmp_path / "no_such") == []

    def test_empty_dir(self, tmp_path):
        assert list_jsonl_files(tmp_path) == []

    def test_finds_jsonl_files(self, tmp_path):
        (tmp_path / "a.jsonl").write_text("")
        (tmp_path / "b.jsonl").write_text("")
        (tmp_path / "c.json").write_text("")
        result = list_jsonl_files(tmp_path)
        assert len(result) == 2
        assert all(p.suffix == ".jsonl" for p in result)


class TestBuildCandidates:
    def test_empty_dirs(self, tmp_path):
        excel_dir = tmp_path / "excel"
        docs_dir = tmp_path / "docs"
        excel_dir.mkdir()
        docs_dir.mkdir()
        result = build_candidates(tmp_path, excel_dir, docs_dir)
        assert result == []

    def test_with_excel_file(self, tmp_path):
        excel_dir = tmp_path / "excel"
        excel_dir.mkdir()
        (excel_dir / "test.xlsx").write_text("")
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        result = build_candidates(tmp_path, excel_dir, docs_dir)
        assert len(result) >= 1
        assert result[0].kind in ("excel", "jsonl_excel")

    def test_candidate_indices_sequential(self, tmp_path):
        excel_dir = tmp_path / "excel"
        excel_dir.mkdir()
        (excel_dir / "a.xlsx").write_text("")
        (excel_dir / "b.xlsx").write_text("")
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        result = build_candidates(tmp_path, excel_dir, docs_dir)
        indices = [c.index for c in result]
        assert indices == list(range(1, len(result) + 1))


class TestRunDocsToJsonl:
    def test_missing_prompts_dir(self, tmp_path):
        result = run_docs_to_jsonl(tmp_path, tmp_path)
        assert result == 1

    def test_converts_docs_to_jsonl(self, tmp_path):
        prompts_dir = tmp_path / "prompts"
        cat_dir = prompts_dir / "(1)_test_category"
        cat_dir.mkdir(parents=True)
        (cat_dir / "(1,1)_hello.md").write_text("# Hello World")
        (cat_dir / "(2,1)_world.md").write_text("# World")
        (cat_dir / "index.md").write_text("# Index")

        output_dir = tmp_path / "output"
        output_dir.mkdir()

        result = run_docs_to_jsonl(tmp_path, output_dir)
        assert result == 0

        jsonl_dir = output_dir / "prompt_jsonl"
        assert jsonl_dir.exists()
        jsonl_files = list(jsonl_dir.glob("*.jsonl"))
        assert len(jsonl_files) == 1

        with open(jsonl_files[0], "r", encoding="utf-8") as f:
            lines = [json.loads(line) for line in f if line.strip()]

        assert len(lines) == 2
        assert lines[0]["category"] == "test_category"
        assert lines[0]["category_id"] == 1
        assert lines[0]["row"] == 1
        assert lines[0]["col"] == 1
        assert lines[0]["title"] == "hello"
        assert lines[0]["content"] == "# Hello World"

    def test_skips_index_files(self, tmp_path):
        prompts_dir = tmp_path / "prompts"
        cat_dir = prompts_dir / "(1)_cat"
        cat_dir.mkdir(parents=True)
        (cat_dir / "index.md").write_text("# Index")
        (cat_dir / "(1,1)_real.md").write_text("real content")

        output_dir = tmp_path / "output"
        output_dir.mkdir()

        run_docs_to_jsonl(tmp_path, output_dir)

        jsonl_files = list((output_dir / "prompt_jsonl").glob("*.jsonl"))
        with open(jsonl_files[0], "r", encoding="utf-8") as f:
            lines = [json.loads(line) for line in f if line.strip()]
        assert len(lines) == 1
        assert lines[0]["title"] == "real"


class TestRunJsonlToExcel:
    def test_empty_jsonl(self, tmp_path):
        jsonl_file = tmp_path / "empty.jsonl"
        jsonl_file.write_text("")
        result = run_jsonl_to_excel(jsonl_file, tmp_path)
        assert result == 1

    def test_converts_jsonl_to_excel(self, tmp_path):
        pytest.importorskip("pandas")
        pytest.importorskip("openpyxl")

        records = [
            {"category_id": 1, "category": "test_cat", "row": 1, "col": 1,
             "title": "Title A", "content": "Content A"},
            {"category_id": 1, "category": "test_cat", "row": 2, "col": 1,
             "title": "Title B", "content": "Content B"},
        ]
        jsonl_file = tmp_path / "test.jsonl"
        with open(jsonl_file, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

        result = run_jsonl_to_excel(jsonl_file, tmp_path)
        assert result == 0

        excel_dir = tmp_path / "prompt_excel"
        assert excel_dir.exists()
        xlsx_files = list(excel_dir.glob("*.xlsx"))
        assert len(xlsx_files) == 1
