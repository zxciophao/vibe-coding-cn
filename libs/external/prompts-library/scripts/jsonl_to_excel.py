import json
import os
import sys
from pathlib import Path

# Add project root to path for shared utilities
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from libs.common.utils.jsonl_io import read_jsonl

import pandas as pd

input_file = "prompt_jsonl/prompt_docs_refactored.jsonl"
output_file = "prompt_excel/prompt_docs_refactored.xlsx"


def process():
    records = read_jsonl(Path(input_file))
    data_by_cat = {}
    for item in records:
        cat = item['category']
        if cat not in data_by_cat:
            data_by_cat[cat] = []

        cell_data = {
            "title": item.get('title', ''),
            "content": item.get('content', '')
        }
        data_by_cat[cat].append(json.dumps(cell_data, ensure_ascii=False))

    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        sorted_cats = sorted(data_by_cat.keys())
        for cat in sorted_cats:
            items = data_by_cat[cat]
            df = pd.DataFrame(items)
            df.to_excel(writer, sheet_name=cat, index=False, header=False)

    print(f"Excel created: {output_file}")


if __name__ == "__main__":
    process()
