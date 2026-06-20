import os
import shutil
import sys
from collections import defaultdict
from pathlib import Path

# Add project root to path for shared utilities
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from libs.common.utils.jsonl_io import read_jsonl, write_jsonl

input_file = "prompt_jsonl/prompt_docs_refactored.jsonl"
output_file = "prompt_jsonl/prompt_docs_refactored_reindexed.jsonl"
backup_file = "prompt_jsonl/prompt_docs_refactored_before_reindex.jsonl.bak"


def reindex_rows():
    # 1. Backup
    shutil.copy(input_file, backup_file)
    print(f"Backup created: {backup_file}")

    # 2. Load and Group
    records = read_jsonl(Path(input_file))
    items_by_cat = defaultdict(list)
    for item in records:
        cat = item.get('category', 'Uncategorized')
        items_by_cat[cat].append(item)

    # 3. Sort and Reindex
    reindexed = []
    for cat in sorted(items_by_cat.keys()):
        items = items_by_cat[cat]
        items.sort(key=lambda x: x.get('row', 0))

        for i, item in enumerate(items):
            item['row'] = i + 1
            reindexed.append(item)

        print(f"Category '{cat}': re-indexed {len(items)} items.")

    write_jsonl(reindexed, Path(output_file))
    print(f"Re-indexed file written: {output_file}")
    print(f"Total items: {len(reindexed)}")

    # Overwrite original
    shutil.move(output_file, input_file)
    print(f"Overwritten original file: {input_file}")


if __name__ == "__main__":
    reindex_rows()
