"""Cross-process writer exclusion and unique same-directory temporaries."""
import multiprocessing as mp
import queue

import pytest

from data_sources.locks import dataset_lock, temporary_output
from web import store


def locked_process(name, directory, events):
    events.put("attempting")
    with dataset_lock(name, directory=directory):
        events.put("entered")


def test_second_process_waits_for_dataset_lock(tmp_path):
    events = mp.Queue()
    with dataset_lock("crypto", directory=tmp_path):
        process = mp.Process(target=locked_process, args=("crypto", str(tmp_path), events))
        process.start()
        assert events.get(timeout=5) == "attempting"
        with pytest.raises(queue.Empty):
            events.get(timeout=0.2)
        assert process.is_alive()
    try:
        assert events.get(timeout=5) == "entered"
    finally:
        process.join(timeout=5)
    assert not process.is_alive()


def test_temporary_output_paths_are_unique_and_same_directory(tmp_path):
    target = tmp_path / "crypto.csv.gz"
    with temporary_output(target) as first:
        assert first.parent == target.parent
        first.write_text("first")
        with temporary_output(target) as second:
            assert second != first
            second.write_text("second")
    assert not target.exists()


def test_build_locked_wraps_fetch_and_build_in_shared_order(monkeypatch):
    calls = []
    class Lock:
        def __enter__(self):
            calls.append("lock")
        def __exit__(self, *args):
            calls.append("unlock")
    monkeypatch.setattr(store, "dataset_lock", lambda name: Lock())
    monkeypatch.setattr(store, "build", lambda name, rebuild=False, progress=None: calls.append(("build", name)) or {"dates": []})
    result = store.build_locked("crypto", fetch=lambda: calls.append("fetch"))
    assert result == {"dates": []}
    assert calls == ["lock", "fetch", ("build", "crypto"), "unlock"]
