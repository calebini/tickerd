from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, TextIO


class EventSinkError(RuntimeError):
    pass


class EventRecordTooLarge(EventSinkError):
    pass


class EventSinkConfigError(ValueError):
    pass


class ListEventSink:
    def __init__(self) -> None:
        self.records: list[dict[str, Any]] = []

    def emit(self, record: dict[str, Any]) -> None:
        self.records.append(record)


class JsonLineEventSink:
    def __init__(self, stream: TextIO | None = None) -> None:
        self.stream = stream or sys.stdout

    def emit(self, record: dict[str, Any]) -> None:
        self.stream.write(json.dumps(record, sort_keys=True) + "\n")
        self.stream.flush()


class JsonlFileEventSink:
    def __init__(self, path: Path | str, *, max_bytes: int | None = None, backup_count: int = 1) -> None:
        self.path = Path(path)
        self.max_bytes = max_bytes
        self.backup_count = backup_count
        if self.max_bytes is not None and self.max_bytes <= 0:
            raise EventSinkConfigError("max_bytes must be positive when configured")
        if self.backup_count < 1:
            raise EventSinkConfigError("backup_count must be >= 1")

    @classmethod
    def bounded(cls, path: Path | str, *, max_bytes: int, backup_count: int) -> "JsonlFileEventSink":
        return cls(path, max_bytes=max_bytes, backup_count=backup_count)

    def emit(self, record: dict[str, Any]) -> None:
        line = json.dumps(record, sort_keys=True) + "\n"
        encoded_len = len(line.encode("utf-8"))
        if self.max_bytes is not None and encoded_len > self.max_bytes:
            raise EventRecordTooLarge("event record exceeds configured max_bytes")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.max_bytes is not None:
            self._rotate_if_needed(encoded_len)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(line)

    def _rotate_if_needed(self, incoming_bytes: int) -> None:
        if self.max_bytes is None or self.max_bytes <= 0:
            return
        if not self.path.exists():
            return
        if self.path.stat().st_size + incoming_bytes <= self.max_bytes:
            return

        oldest = self.path.with_name(f"{self.path.name}.{self.backup_count}")
        if oldest.exists():
            oldest.unlink()

        for index in range(self.backup_count - 1, 0, -1):
            source = self.path.with_name(f"{self.path.name}.{index}")
            if source.exists():
                source.replace(self.path.with_name(f"{self.path.name}.{index + 1}"))

        self.path.replace(self.path.with_name(f"{self.path.name}.1"))
