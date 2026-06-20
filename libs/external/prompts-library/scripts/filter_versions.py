import json
import os
import shutil
import sys
from pathlib import Path

# Add project root to path for shared utilities
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from libs.common.utils.jsonl_io import read_jsonl, write_jsonl

input_file = "prompt_jsonl/prompt_docs_refactored.jsonl"
output_file = "prompt_jsonl/prompt_docs_refactored_clean.jsonl"
backup_file = "prompt_jsonl/prompt_docs_refactored.jsonl.bak"


def filter_versions():
    # 1. Backup
    shutil.copy(input_file, backup_file)
    print(f"Backup created: {backup_file}")

    # 2. Group by (category, row) and find max col
    records = read_jsonl(Path(input_file))
    latest_versions = {}

    for item in records:
        cat = item.get('category', 'Uncategorized')
        row = item.get('row', 0)
        col = item.get('col', 0)

        key = (cat, row)

        if key not in latest_versions:
            latest_versions[key] = item
        else:
            if col > latest_versions[key].get('col', 0):
                latest_versions[key] = item

    # 3. Write filtered data
    sorted_keys = sorted(latest_versions.keys(), key=lambda x: (x[0], x[1]))
    filtered = [latest_versions[key] for key in sorted_keys]
    write_jsonl(filtered, Path(output_file))

    print(f"Filtered file written: {output_file}")
    print(f"Total prompts retained: {len(filtered)}")

    # Overwrite original for downstream scripts
    shutil.move(output_file, input_file)
    print(f"Overwritten original file: {input_file}")


if __name__ == "__main__":
    filter_versions()
