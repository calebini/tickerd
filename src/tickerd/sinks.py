from __future__ import annotations

import json
from pathlib import Path

from .types import HealthSnapshot


class MemoryHealthSink:
    def __init__(self) -> None:
        self.snapshots: list[HealthSnapshot] = []

    def write(self, snapshot: HealthSnapshot) -> None:
        self.snapshots.append(snapshot)


class JsonFileHealthSink:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)

    def write(self, snapshot: HealthSnapshot) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(snapshot.as_record(), sort_keys=True), encoding="utf-8")
        tmp.replace(self.path)
