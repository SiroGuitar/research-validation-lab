import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from statistics import fmean


def utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Timestamp must include a UTC offset")
    return parsed.astimezone(timezone.utc)


def trailing_mean(values: list[int], width: int) -> list[float | None]:
    """At each decision use only fully observed preceding samples."""
    if width < 1:
        raise ValueError("Window width must be positive")
    return [fmean(values[i - width:i]) if i >= width else None for i in range(len(values))]


@dataclass(frozen=True)
class Decision:
    identifier: str
    decided_at: str
    feature_available_at: str
    value: int


class Ledger:
    def __init__(self, db: sqlite3.Connection):
        self.db = db
        db.executescript("""
            CREATE TABLE IF NOT EXISTS decisions (
                id TEXT PRIMARY KEY, decided TEXT NOT NULL, available TEXT NOT NULL,
                value INTEGER NOT NULL
            );
            CREATE TRIGGER IF NOT EXISTS decisions_no_update BEFORE UPDATE ON decisions
            BEGIN SELECT RAISE(ABORT, 'append only'); END;
            CREATE TRIGGER IF NOT EXISTS decisions_no_delete BEFORE DELETE ON decisions
            BEGIN SELECT RAISE(ABORT, 'append only'); END;
        """)

    def record(self, item: Decision) -> bool:
        decided = utc(item.decided_at)
        available = utc(item.feature_available_at)
        if available > decided:
            raise ValueError("Feature was not available at decision time")
        if not item.identifier.strip():
            raise ValueError("A decision ID is required")
        row = (item.identifier, decided.isoformat(), available.isoformat(), item.value)
        with self.db:
            try:
                self.db.execute("INSERT INTO decisions VALUES (?, ?, ?, ?)", row)
            except sqlite3.IntegrityError:
                existing = self.db.execute("SELECT * FROM decisions WHERE id = ?", row[:1]).fetchone()
                if existing != row:
                    raise ValueError("Conflicting decision ID") from None
                return False
        return True

    def count(self) -> int:
        return self.db.execute("SELECT count(*) FROM decisions").fetchone()[0]


def gate(sample_count: int, required: int) -> str:
    if sample_count < 0 or required < 1:
        raise ValueError("Invalid sample gate")
    return "minimum_met" if sample_count >= required else "insufficient_sample"


def demo() -> dict:
    db = sqlite3.connect(":memory:")
    try:
        ledger = Ledger(db)
        start = "2026-01-02T10:00:00+00:00"
        end = "2026-01-02T10:01:00+00:00"
        first = Decision("sample-1", end, start, 12)
        ledger.record(first)
        ledger.record(first)
        ledger.record(Decision("sample-2", end, start, 14))
        try:
            ledger.record(Decision("future", start, end, 99))
        except ValueError:
            future_rejected = True
        else:
            future_rejected = False
        count = ledger.count()
        return {"source": "synthetic", "lagged_mean": trailing_mean([12, 14, 16, 18], 2),
                "unique_decisions": count, "future_feature_rejected": future_rejected,
                "sample_gate": gate(count, 3)}
    finally:
        db.close()


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
