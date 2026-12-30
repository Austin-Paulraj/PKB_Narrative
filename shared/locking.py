"""Per-project exclusive lock with process-identity stale recovery."""

from __future__ import annotations

import json
import os
from pathlib import Path


class LockBusy(Exception):
    def __init__(self, reason: str = "overlap_lock"):
        self.reason = reason
        super().__init__(reason)


def process_identity(pid: int) -> dict | None:
    if pid <= 0:
        return None
    if os.name == "nt":
        return _windows_identity(pid)
    try:
        os.kill(pid, 0)
    except OSError:
        return None
    start = None
    stat_path = Path(f"/proc/{pid}/stat")
    if stat_path.is_file():
        parts = stat_path.read_text(encoding="utf-8").split()
        if len(parts) > 21:
            start = parts[21]
    return {"pid": pid, "alive": True, "start": start, "name": None}


def _windows_identity(pid: int) -> dict | None:
    import ctypes
    from ctypes import wintypes

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        creation = wintypes.FILETIME()
        exit_time = wintypes.FILETIME()
        kernel = wintypes.FILETIME()
        user = wintypes.FILETIME()
        ok = kernel32.GetProcessTimes(
            handle,
            ctypes.byref(creation),
            ctypes.byref(exit_time),
            ctypes.byref(kernel),
            ctypes.byref(user),
        )
        if not ok:
            return {"pid": pid, "alive": True, "start": None, "name": None}
        start = (creation.dwHighDateTime << 32) | creation.dwLowDateTime
        exit_code = wintypes.DWORD()
        kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
        alive = exit_code.value == 259  # STILL_ACTIVE
        if not alive:
            return None
        return {"pid": pid, "alive": True, "start": str(start), "name": None}
    finally:
        kernel32.CloseHandle(handle)


def read_lock(path: Path) -> dict | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return {"pid": None, "raw": text}
    try:
        payload = json.loads(text)
        if isinstance(payload, dict):
            return payload
    except json.JSONDecodeError:
        pass
    try:
        return {"pid": int(text), "legacy": True}
    except ValueError:
        return {"pid": None, "raw": text}


def lock_owner_alive(payload: dict | None) -> bool | None:
    if not payload:
        return False
    pid = payload.get("pid")
    if not isinstance(pid, int):
        return None
    identity = process_identity(pid)
    if identity is None:
        return False
    recorded_start = payload.get("start")
    if recorded_start and identity.get("start") and str(recorded_start) != str(identity.get("start")):
        return False
    return True


def recover_stale_lock(path: Path) -> str:
    payload = read_lock(path)
    if payload is None:
        return "absent"
    alive = lock_owner_alive(payload)
    if alive is True:
        return "active"
    if alive is None:
        return "ambiguous"
    path.unlink(missing_ok=True)
    return "recovered"


class RunLock:
    def __init__(self, path: Path, run_id: str):
        self.path = path
        self.run_id = run_id
        self._fd: int | None = None

    def __enter__(self) -> "RunLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        status = recover_stale_lock(self.path)
        if status == "active":
            raise LockBusy("overlap_lock")
        if status == "ambiguous":
            raise LockBusy("lock_owner_ambiguous")
        try:
            self._fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise LockBusy("overlap_lock") from exc
        identity = process_identity(os.getpid()) or {"pid": os.getpid(), "start": None}
        payload = {
            "run_id": self.run_id,
            "pid": os.getpid(),
            "start": identity.get("start"),
            "host": os.environ.get("COMPUTERNAME") or os.environ.get("HOSTNAME") or "",
        }
        os.write(self._fd, json.dumps(payload).encode("utf-8"))
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._fd is not None:
            os.close(self._fd)
            self.path.unlink(missing_ok=True)
            self._fd = None
