"""Fetch the yearly job-ad files, safely repeatable."""
import re
import zipfile
from pathlib import Path

import requests

from .config import FIRST_YEAR, HISTORY_URL, LANDING


def download(period: str, landing: Path = LANDING) -> dict:
    """Skips a file that is already here with the right size. An interrupted download continues where it stopped."""
    url, out = f"{HISTORY_URL}/{period}.jsonl.zip", landing / f"{period}.zip"
    landing.mkdir(parents=True, exist_ok=True)
    size = int(requests.head(url, timeout=60, allow_redirects=True).headers["content-length"])
    if out.exists() and out.stat().st_size == size:
        return {"period": period, "bytes": size, "status": "already here"}
    part = out.with_suffix(".part")
    have = part.stat().st_size if part.exists() else 0
    if have > size:
        part.unlink()
        have = 0
    if have < size:
        with requests.get(url, stream=True, timeout=(20, 120), headers={"Range": f"bytes={have}-"} if have else {}) as r:
            r.raise_for_status()
            with open(part, "ab" if r.status_code == 206 else "wb") as f:
                for block in r.iter_content(1 << 20):
                    f.write(block)
    if part.stat().st_size != size:
        raise OSError(f"{period}: got {part.stat().st_size:,} bytes, expected {size:,}. Run again to continue")
    if not zipfile.is_zipfile(part):
        raise OSError(f"{period}: the download is not a zip file")
    part.replace(out)
    return {"period": period, "bytes": size, "status": "downloaded"}


def available() -> list[str]:
    """Periods on the server right now, from 2019 on, so a new quarter is noticed without a code change."""
    r = requests.get(f"{HISTORY_URL}/", timeout=60)
    r.raise_for_status()
    found = sorted(p for p in set(re.findall(r"(20\d\d(?:-Q[1-4])?)\.jsonl\.zip", r.text)) if int(p[:4]) >= FIRST_YEAR)
    if not found:
        raise RuntimeError(f"no yearly files found at {HISTORY_URL}/. The page may have changed")
    return found
