from __future__ import annotations

import fcntl
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO

from .types import OwnerInfo, OwnershipRecord


class OwnershipError(RuntimeError):
    pass


class AcquisitionCleanupError(OwnershipError):
    """Acquisition failed first; releasing its partial resources failed second."""

    cleanup_reason = "ownership_release_failed"


def _age_ms(then: datetime, now: datetime) -> int:
    return int((now - then).total_seconds() * 1000)


class InMemoryLease:
    def __init__(self, backend: "InMemoryLockBackend", owner: OwnerInfo, now: datetime, stale_after_ms: int) -> None:
        self.backend = backend
        self.owner = owner
        self.released = False
        self.stale_after_ms = stale_after_ms
        self._record: OwnershipRecord | None = None
        self.refresh(now)

    def refresh(self, now: datetime) -> None:
        if self.released:
            raise OwnershipError("cannot refresh released lease")
        if self._record is not None and (
            self.backend._owner is not self._record or _age_ms(self._record.heartbeat_ts_utc, now) > self.stale_after_ms
        ):
            raise OwnershipError("ownership expired or was replaced")
        self._record = OwnershipRecord(
            self.owner.owner_id,
            self.owner.pid,
            self.owner.hostname,
            now,
        )
        self.backend._owner = self._record

    def release(self) -> None:
        if self.backend._owner is self._record:
            self.backend._owner = None  # noqa: SLF001
        self.released = True


class InMemoryLockBackend:
    def __init__(self) -> None:
        self._owner: OwnershipRecord | None = None

    def acquire(self, owner: OwnerInfo, *, timeout_ms: int, stale_after_ms: int) -> InMemoryLease:
        now = datetime.now(UTC)
        if self._owner is not None and _age_ms(self._owner.heartbeat_ts_utc, now) <= stale_after_ms:
            raise OwnershipError("active owner already holds singleton lock")
        return InMemoryLease(self, owner, now, stale_after_ms)

    def current_owner(self) -> OwnershipRecord | None:
        return self._owner


class FileLockLease:
    def __init__(self, fd: TextIO, owner_path: Path, owner: OwnerInfo) -> None:
        self._fd = fd
        self._owner_path = owner_path
        self._owner = owner
        self._released = False

    def refresh(self, now: datetime) -> None:
        if self._released:
            raise OwnershipError("cannot refresh released lease")
        record = OwnershipRecord(self._owner.owner_id, self._owner.pid, self._owner.hostname, now)
        self._owner_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._owner_path.with_suffix(self._owner_path.suffix + ".tmp")
        tmp.write_text(json.dumps(record.as_record(), sort_keys=True), encoding="utf-8")
        tmp.replace(self._owner_path)

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        try:
            fcntl.flock(self._fd.fileno(), fcntl.LOCK_UN)
        finally:
            self._fd.close()


class FileLockBackend:
    def __init__(self, lock_path: Path | str, owner_path: Path | str) -> None:
        self.lock_path = Path(lock_path)
        self.owner_path = Path(owner_path)

    def acquire(self, owner: OwnerInfo, *, timeout_ms: int, stale_after_ms: int) -> FileLockLease:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + (timeout_ms / 1000)
        fd = self.lock_path.open("a+", encoding="utf-8")
        lease = None
        try:
            while True:
                try:
                    fcntl.flock(fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError as exc:
                    if time.monotonic() >= deadline:
                        current = self.current_owner()
                        if current and _age_ms(current.heartbeat_ts_utc, datetime.now(UTC)) > stale_after_ms:
                            raise OwnershipError("owner appears stale but process lock is still held") from exc
                        raise OwnershipError("active owner already holds singleton lock") from exc
                    time.sleep(min(0.05, max(0, deadline - time.monotonic())))
            lease = FileLockLease(fd, self.owner_path, owner)
            lease.refresh(datetime.now(UTC))
            return lease
        except BaseException:
            try:
                if lease is not None:
                    lease.release()
                else:
                    fd.close()
            except Exception as cleanup_error:
                raise AcquisitionCleanupError("partial acquisition cleanup failed") from cleanup_error
            raise

    def current_owner(self) -> OwnershipRecord | None:
        if not self.owner_path.exists():
            return None
        try:
            payload = json.loads(self.owner_path.read_text(encoding="utf-8"))
            return OwnershipRecord(
                owner_id=str(payload["owner_id"]),
                pid=int(payload["pid"]),
                hostname=str(payload["hostname"]),
                heartbeat_ts_utc=datetime.fromisoformat(str(payload["heartbeat_ts_utc"])),
            )
        except Exception:
            return None
