"""Local, single-user JSON storage."""
import json
from pathlib import Path


def load_records(path):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as file:
        records = json.load(file)
    if not isinstance(records, list) or not all(isinstance(row, dict) for row in records):
        raise ValueError("Invalid saved data")
    return records


def save_records(path, records):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)
