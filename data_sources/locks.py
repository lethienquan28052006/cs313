"""POSIX filesystem locks and safe temporary outputs shared by CLI and server."""
from __future__ import annotations

import fcntl
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK_DIR = ROOT / "data" / "processed" / ".locks"


@contextmanager
def dataset_lock(name: str, directory: Path | str = LOCK_DIR):
    """Serialize all cooperating fetch+build writers for one dataset on this host."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}.lock"
    with path.open("a+b") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


@contextmanager
def temporary_output(target: Path):
    """Yield a unique same-directory path and clean it unless atomically replaced."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=target.parent)
    os.close(descriptor)
    temporary = Path(name)
    try:
        yield temporary
    finally:
        if temporary.exists():
            temporary.unlink()
