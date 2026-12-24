"""Read the yearly job-ad files and keep one small row per ad.

The files hold 36 GB of JSON, so they are read straight from the zip, one line at a time, never unpacked.
Free text goes in, but only skills, a few labels and hash keys come out. Names, phone numbers, e-mail
addresses and the ad text itself are never written, because many ads name a contact person.
"""
import csv
import hashlib
import json
import re
import zipfile
from collections import Counter
from datetime import date
from functools import lru_cache
from pathlib import Path

import orjson
import pyarrow as pa
import pyarrow.parquet as pq

from .config import LAKE, LANDING, REFERENCE
from .roles import level, role
from .skills import ai_talk, matcher

SCHEMA = pa.schema([
    ("ad_id", pa.string()), ("published", pa.date32()), ("field", pa.string()), ("occupation", pa.string()),
    ("role", pa.string()), ("level", pa.string()), ("language", pa.string()), ("region", pa.string()),
    ("vacancies", pa.int32()), ("employer_key", pa.string()), ("text_key", pa.string()), ("has_text", pa.bool_()),
    ("ai_talk", pa.string()), ("ai_in_headline", pa.bool_()), ("skills", pa.list_(pa.string())),
])
IT_FIELD = "Data/IT"
FIRST_DAY = date(2019, 1, 1)
SWEDISH = re.compile(r"\b(?:och|att|är|för|som|med|på|av|du|vi)\b", re.IGNORECASE)
NOT_LETTERS = bytes(i for i in range(128) if not chr(i).isalpha())
ENGLISH = re.compile(r"\b(?:and|the|of|to|with|you|we|for|our|is)\b", re.IGNORECASE)


@lru_cache
def codes() -> dict[str, tuple[str, str]]:
    with open(REFERENCE / "occupation_codes.csv", newline="", encoding="utf-8") as f:
        return {r["code"]: (r["occupation"], r["field"]) for r in csv.DictReader(f)}


def first(value) -> dict:
    """The agency switched between a single object and a list in 2023, and back in 2026."""
    if isinstance(value, list):
        return next((v for v in value if v.get("original_value")), value[0]) if value else {}
    return value or {}


def language(text: str) -> str:
    sample = text[:1000]
    return "en" if len(ENGLISH.findall(sample)) > len(SWEDISH.findall(sample)) else "sv"


def key(value: bytes) -> str:
    return hashlib.blake2b(value, digest_size=8).hexdigest()


def normalised(text: str) -> bytes:
    """Two postings of one ad often differ only in dates, reference numbers and spacing."""
    return text.lower().encode().translate(None, NOT_LETTERS)


def to_row(ad: dict) -> dict:
    occupation, field = first(ad.get("occupation")), first(ad.get("occupation_field")).get("label")
    label = occupation.get("label")
    if not label:      # the 2019 file has codes only
        label, field = codes().get(str(occupation.get("legacy_ams_taxonomy_id")), (None, None))
    headline = ad.get("headline") or ""
    text = (ad.get("description") or {}).get("text") or ""
    whole = f"{headline}\n{text}"
    employer = ad.get("employer") or {}
    found_role = role(headline, label, field == IT_FIELD)
    return {
        "ad_id": str(ad["id"]), "published": date.fromisoformat(ad["publication_date"][:10]), "field": field, "occupation": label,
        "role": found_role, "level": level(headline) if found_role else None, "language": language(text) if text else None,
        "region": (ad.get("workplace_address") or {}).get("region"), "vacancies": ad.get("number_of_vacancies") or 1,
        "employer_key": key((employer.get("name") or "").lower().strip().encode()), "text_key": key(normalised(text)) if text else None,
        "has_text": bool(text.strip()), "ai_talk": ai_talk(whole), "ai_in_headline": ai_talk(headline) is not None,
        "skills": matcher().find(whole) if found_role else [],
    }


def lines(path: Path):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith(".jsonl")]
        if len(names) != 1:
            raise ValueError(f"{path.name}: expected one .jsonl file inside, found {names}")
        with z.open(names[0]) as f:
            yield from f


def check(stats: dict) -> dict:
    """Stop here if a file looks wrong, before it reaches any number."""
    read = stats["read"]
    problems = [text for bad, text in [
        (read == 0, "the file is empty"),
        (stats["bad_date"] > 0.01 * read, f"{stats['bad_date']:,} ads have an impossible date"),
        (stats["no_text"] > 0.10 * read, f"{stats['no_text']:,} ads have no text"),
        (stats["no_occupation"] > 0.02 * read, f"{stats['no_occupation']:,} ads have no known occupation"),
        (stats["tech"] < 0.02 * read, f"only {stats['tech']:,} tech jobs were recognised"),
    ] if bad]
    if problems:
        raise ValueError(f"{stats['period']}: " + "; ".join(problems))
    return stats


def extract(period: str, landing: Path = LANDING, lake: Path = LAKE, batch: int = 50_000) -> dict:
    """One source file -> one Parquet file. Returns the counts that the quality checks use."""
    out = lake / "ads" / f"{period}.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(".part")
    stats, rows, newest = Counter(), [], date(int(period[:4]), 12, 31)
    with pq.ParquetWriter(part, SCHEMA, compression="zstd") as writer:
        def flush():
            writer.write_table(pa.Table.from_pylist(rows, SCHEMA))
            rows.clear()
        for line in lines(landing / f"{period}.zip"):
            stats["read"] += 1
            row = to_row(orjson.loads(line))
            if not FIRST_DAY <= row["published"] <= newest:      # a few ads are dated 2051 or 2099
                stats["bad_date"] += 1
                continue
            stats["kept"] += 1
            stats["no_text"] += not row["has_text"]
            stats["no_occupation"] += row["occupation"] is None
            stats["tech"] += row["role"] is not None
            rows.append(row)
            if len(rows) >= batch:
                flush()
        flush()
    result = check({"period": period, **{k: stats[k] for k in ("read", "kept", "bad_date", "no_text", "no_occupation", "tech")}})
    part.replace(out)
    out.with_suffix(".json").write_text(json.dumps(result))
    return result
