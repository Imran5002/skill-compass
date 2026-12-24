"""Keep a table of the ads that are open right now.

The first run downloads the agency's snapshot of every open ad. Later runs ask only for what changed since
the last one: new and edited ads replace the old row, removed ads are deleted.
"""
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import orjson
import pyarrow as pa
import pyarrow.parquet as pq
import requests

from .config import API_URL, LAKE
from .extract import SCHEMA, to_row

SWEDEN = ZoneInfo("Europe/Stockholm")      # the API speaks Swedish local time
OVERLAP = timedelta(minutes=10)            # asked for again on purpose. Applying a change twice does no harm
STALE = timedelta(days=7)                  # after a longer gap a new snapshot is quicker than the changes


def change(ad: dict) -> tuple[str, dict | None]:
    """An ad number with its new row, or with None when the ad was taken down."""
    return str(ad["id"]), None if ad.get("removed") else to_row(ad)


def fetch(path: str, params: dict | None = None, tries: int = 4) -> list[tuple[str, dict | None]]:
    """Ads are shrunk to small rows while they arrive: a snapshot is 300 MB and takes about ten minutes."""
    for attempt in range(tries):
        try:
            with requests.get(f"{API_URL}/{path}", params=params, headers={"accept": "application/jsonl"}, stream=True, timeout=(20, 300)) as r:
                if r.status_code == 429 or r.status_code >= 500:
                    raise requests.HTTPError(f"HTTP {r.status_code}", response=r)
                r.raise_for_status()
                return [change(orjson.loads(line)) for line in r.iter_lines(chunk_size=1 << 20) if line.strip()]
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError, requests.HTTPError) as error:
            response = getattr(error, "response", None)
            if attempt == tries - 1 or (response is not None and response.status_code < 500 and response.status_code != 429):
                raise
            time.sleep(10 * 2 ** attempt)


def apply(rows: dict[str, dict], changes: list[tuple[str, dict | None]]) -> tuple[int, int]:
    """Put changes into the table. Returns (written, removed)."""
    written = removed = 0
    for ad_id, row in changes:
        if row is None:
            removed += rows.pop(ad_id, None) is not None
        else:
            rows[ad_id] = row
            written += 1
    return written, removed


def refresh(lake: Path = LAKE, now: datetime | None = None) -> dict:
    table, state_file = lake / "live.parquet", lake / "live_state.json"
    now = now or datetime.now(SWEDEN)
    since = datetime.fromisoformat(json.loads(state_file.read_text())["as_of"]) if state_file.exists() and table.exists() else None
    if since and now - since < STALE:
        rows = {r["ad_id"]: r for r in pq.read_table(table).to_pylist()}
        changes, mode = fetch("v2/stream", {"updated-after": f"{(since - OVERLAP).astimezone(SWEDEN):%Y-%m-%dT%H:%M:%S}"}), "changes"
    else:
        rows, changes, mode = {}, fetch("v2/snapshot"), "snapshot"
        if len(changes) < 5_000:
            raise RuntimeError(f"the snapshot has only {len(changes)} ads, which cannot be all open jobs in Sweden")
    written, removed = apply(rows, changes)
    lake.mkdir(parents=True, exist_ok=True)
    part = table.with_suffix(".part")
    pq.write_table(pa.Table.from_pylist(list(rows.values()), SCHEMA), part, compression="zstd")
    part.replace(table)
    state = {"as_of": now.isoformat(timespec="seconds"), "mode": mode, "open": len(rows), "written": written, "removed": removed}
    state_file.write_text(json.dumps(state))
    return state
