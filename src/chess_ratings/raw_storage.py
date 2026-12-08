import json
from datetime import date

from paths import DATA_DIR
from pathlib import Path


class RawStorage:
    """Appends each fetched record to a per-section JSONL (JSON Lines) file."""

    def __init__(self, run_id: str):
        self.path = DATA_DIR / f"progress_{date.today()}_{run_id}.jsonl"  # f"progress_2026-11-19.jsonl"

    def load(self) -> dict:
        """Returns {key: api_response} for everything saved so far."""
        saved = {}
        if not self.path.exists():
            return saved

        with self.path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue  # half-written last line after a hard stop
                saved[record["key"]] = record["data"]
        return saved

    def save(self, key, data: dict) -> None:
        """Appends one record. Reopening each time means it's on disk immediately."""
        # Save the raw API response data
        record = {
            "key": key,
            "data": data
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

