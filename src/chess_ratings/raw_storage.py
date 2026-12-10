import json
import paths

from datetime import date
from paths import RAW_DIR


class RawStorage:
    """Appends each fetched record to a per-section JSONL (JSON Lines) file."""

    def __init__(self, run_id: str):
        self.path = RAW_DIR / f"progress_{date.today()}_{run_id}.jsonl"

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
        paths.RAW_DIR.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

