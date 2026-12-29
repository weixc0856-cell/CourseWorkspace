"""Cross-process file lock with stale-lock recovery.

The lock is a file created with O_CREAT | O_EXCL. It records the owner PID,
task id, host and timestamps. A lock is considered stale when its owner PID is
gone. Age alone cannot evict a live local owner.
"""

from __future__ import annotations

import json
import os
import socket
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


def default_gpu_lock_path(fallback: Path | None = None) -> Path | None:
    """Return ``AI_GPU_LOCK_PATH`` when configured, otherwise ``fallback``."""
    raw = os.environ.get("AI_GPU_LOCK_PATH", "").strip()
    if raw:
        return Path(raw).expanduser().resolve()
    return fallback


class LockTimeout(RuntimeError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        ERROR_ACCESS_DENIED = 5
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return ctypes.get_last_error() == ERROR_ACCESS_DENIED
        try:
            code = ctypes.c_ulong()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value == STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


@dataclass
class LockInfo:
    pid: int
    task_id: str
    host: str
    created_at: str
    acquired_at: float

    def to_dict(self) -> dict:
        return {
            "pid": self.pid,
            "task_id": self.task_id,
            "host": self.host,
            "created_at": self.created_at,
            "acquired_at": self.acquired_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LockInfo":
        # Accept both CourseWorkspace's schema (task_id/host/ISO created_at/float acquired_at)
        # and the shared GPU lock schema (name/float created_at).
        raw_acquired = data.get("acquired_at")
        raw_created = data.get("created_at")
        acquired_at = 0.0
        if raw_acquired is not None and raw_acquired != "":
            acquired_at = float(raw_acquired)
        elif raw_created is not None and raw_created != "":
            if isinstance(raw_created, (int, float)):
                acquired_at = float(raw_created)
            elif isinstance(raw_created, str):
                text = raw_created.strip()
                try:
                    acquired_at = float(text)
                except ValueError:
                    iso = text[:-1] + "+00:00" if text.endswith("Z") else text
                    dt = datetime.fromisoformat(iso)
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    acquired_at = dt.timestamp()
        return cls(
            pid=int(data.get("pid", 0)),
            task_id=str(data.get("task_id") or data.get("name") or ""),
            host=str(data.get("host", "")),
            created_at=str(raw_created or ""),
            acquired_at=acquired_at,
        )


class FileLock:
    """Cross-process mutex backed by an exclusively-created file."""

    def __init__(
        self,
        path: Path,
        *,
        task_id: str | None = None,
        timeout_s: float = 1800.0,
        stale_after_s: float = 3600.0,
        poll_s: float = 0.25,
    ):
        self.path = Path(path)
        self.task_id = task_id or uuid.uuid4().hex[:12]
        self.timeout_s = timeout_s
        self.stale_after_s = stale_after_s
        self.poll_s = poll_s
        self._held = False

    # -- inspection -----------------------------------------------------
    def read(self) -> LockInfo | None:
        try:
            raw = self.path.read_text(encoding="utf-8")
        except (FileNotFoundError, OSError):
            return None
        try:
            return LockInfo.from_dict(json.loads(raw))
        except (ValueError, TypeError):
            return None

    def is_stale(self, info: LockInfo | None) -> bool:
        if info is None:
            # Guard against a racing creator that has not finished writing yet.
            try:
                age = time.time() - self.path.stat().st_mtime
                if age < 2.0 and self.path.stat().st_size == 0:
                    return False
            except OSError:
                pass
            return True
        if info.host and info.host.casefold() != socket.gethostname().casefold():
            return (time.time() - info.acquired_at) > self.stale_after_s
        return not pid_alive(info.pid)

    def _create_atomically(self, info: LockInfo) -> bool:
        """Write metadata to a private temp file and link it into ``self.path``.

        Because the file is populated before becoming visible at ``self.path``,
        a concurrent reader never sees a half-written or 0-byte lock file.
        Falls back to O_CREAT|O_EXCL when hardlinks are unsupported.
        """
        payload = json.dumps(info.to_dict())
        tmp = self.path.with_name(f".{self.path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
        try:
            with tmp.open("w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            try:
                os.link(tmp, self.path)
                return True
            except FileExistsError:
                return False
            except OSError:
                # Fallback for filesystems that disallow hard links.
                try:
                    fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
                except FileExistsError:
                    return False
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    handle.write(payload)
                    handle.flush()
                    os.fsync(handle.fileno())
                return True
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    # -- acquire / release ---------------------------------------------
    def acquire(self) -> "FileLock":
        deadline = time.monotonic() + self.timeout_s
        self.path.parent.mkdir(parents=True, exist_ok=True)
        while True:
            info = LockInfo(
                pid=os.getpid(),
                task_id=self.task_id,
                host=socket.gethostname(),
                created_at=_now(),
                acquired_at=time.time(),
            )
            if self._create_atomically(info):
                self._held = True
                return self
            existing = self.read()
            if self.is_stale(existing):
                self._remove_if_unchanged(existing)
                continue
            if time.monotonic() >= deadline:
                holder = f"pid={existing.pid} task={existing.task_id}" if existing else "unknown"
                raise LockTimeout(
                    f"timed out after {self.timeout_s:.0f}s waiting for {self.path} ({holder})"
                )
            time.sleep(self.poll_s)

    def _remove_if_unchanged(self, info: LockInfo | None) -> None:
        current = self.read()
        if info is None:
            if current is not None:
                return
        elif current is None or current.pid != info.pid or current.task_id != info.task_id:
            return
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            pass

    def release(self) -> None:
        if not self._held:
            return
        current = self.read()
        if current is not None and current.pid == os.getpid() and current.task_id == self.task_id:
            for _ in range(3):
                try:
                    self.path.unlink()
                    break
                except FileNotFoundError:
                    break
                except PermissionError:
                    time.sleep(0.05)
                except OSError:
                    break
        self._held = False

    def __enter__(self) -> "FileLock":
        return self.acquire()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()
