import json
from datetime import datetime, timedelta

import pytest

from compass import live


def row(n):
    return {"ad_id": n, "published": datetime(2026, 1, 1).date(), "skills": []}


def test_changes_are_applied_in_order_and_twice_does_no_harm():
    rows = {"1": row("1"), "2": row("2")}
    changes = [("3", row("3")), ("1", None), ("9", None)]
    assert live.apply(rows, changes) == (1, 1)
    assert set(rows) == {"2", "3"}
    assert live.apply(rows, changes) == (1, 0)
    assert set(rows) == {"2", "3"}


def test_first_run_takes_a_snapshot_and_the_next_one_only_changes(tmp_path, monkeypatch):
    asked = []

    def fake(path, params=None):
        asked.append((path, params))
        return [(str(i), row(str(i))) for i in range(6000)] if "snapshot" in path else [("0", None)]
    monkeypatch.setattr(live, "fetch", fake)
    start = datetime(2026, 1, 10, 12, 0, tzinfo=live.SWEDEN)
    assert live.refresh(tmp_path, start)["open"] == 6000
    second = live.refresh(tmp_path, start + timedelta(hours=5))
    assert (second["mode"], second["open"]) == ("changes", 5999)
    assert asked[1][1] == {"updated-after": "2026-01-10T11:50:00"}      # ten minutes of overlap, Swedish time
    assert live.refresh(tmp_path, start + timedelta(days=30))["mode"] == "snapshot"


def test_a_short_snapshot_does_not_replace_a_good_table(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "fetch", lambda path, params=None: [("1", row("1"))])
    with pytest.raises(RuntimeError, match="only 1 ads"):
        live.refresh(tmp_path)
    assert not (tmp_path / "live.parquet").exists()
    (tmp_path / "live_state.json").write_text(json.dumps({"as_of": "2026-01-01T00:00:00+01:00"}))
    with pytest.raises(RuntimeError):      # a state without its table starts over
        live.refresh(tmp_path)
