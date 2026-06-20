#!/usr/bin/env python3
"""
将 prompt_docs 目录下的 md 文件转换为 JSONL 格式

用法:
  python md_to_jsonl.py <prompt_docs目录>
  python md_to_jsonl.py prompt_docs/prompt_docs_2025_1222_004537
"""
import os
import sys
from pathlib import Path

# Add project root to path for shared utilities
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from libs.common.utils.prompt_fs import docs_to_jsonl_records
from libs.common.utils.jsonl_io import write_jsonl

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_ROOT / "prompt_jsonl"


def convert(docs_dir: Path):
    prompts_dir = docs_dir / "prompts"
    if not prompts_dir.exists():
        print(f"❌ 找不到 prompts 目录: {prompts_dir}")
        return

    records = docs_to_jsonl_records(docs_dir)
    if not records:
        print(f"❌ 未找到有效的提示词文件: {docs_dir}")
        return

    output_file = OUTPUT_DIR / f"{docs_dir.name}.jsonl"
    write_jsonl(records, output_file)
    print(f"✅ 转换完成: {len(records)} 条 → {output_file}")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    docs_dir = Path(sys.argv[1])
    if not docs_dir.is_absolute():
        docs_dir = REPO_ROOT / docs_dir

    convert(docs_dir)


if __name__ == "__main__":
    main()
