"""Compare the skills found by the rules with skills read by eye in a fixed random sample of ads.

reference/labels.csv holds ad numbers and labels only. The texts are looked up in the source files, so nobody's
job ad is copied into this repository. The sample and its labels were fixed before the rules were run on it.
"""
import csv
from collections import defaultdict
from pathlib import Path

import orjson

from .config import LANDING, REFERENCE
from .extract import lines
from .skills import matcher


def evaluate(landing: Path = LANDING, labels: Path = REFERENCE / "labels.csv") -> dict:
    with open(labels, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    wanted = defaultdict(dict)
    for r in rows:
        wanted[r["period"]][r["ad_id"]] = r
    result, mistakes = {}, []
    for period, ads in wanted.items():
        left = {i.encode(): i for i in ads}
        for line in lines(landing / f"{period}.zip"):
            if any(i in line for i in left):
                ad = orjson.loads(line)
                if (row := ads.get(str(ad["id"]))) and left.pop(str(ad["id"]).encode(), None):
                    truth = set(filter(None, row["skills"].split(";")))
                    found = set(matcher().find(f"{ad['headline']}\n{ad['description']['text']}"))
                    c = result.setdefault(row["sample"], {"ads": 0, "labels": 0, "right": 0, "wrong": 0, "missed": 0})
                    c["ads"] += 1
                    c["labels"] += len(truth)
                    c["right"] += len(truth & found)
                    c["wrong"] += len(found - truth)
                    c["missed"] += len(truth - found)
                    mistakes += [{"ad_id": row["ad_id"], "skill": s, "kind": "wrong"} for s in sorted(found - truth)]
                    mistakes += [{"ad_id": row["ad_id"], "skill": s, "kind": "missed"} for s in sorted(truth - found)]
            if not left:
                break
        if left:
            raise ValueError(f"{period}: labelled ads not found in the source file: {sorted(left.values())}")
    for c in result.values():
        c["precision"] = c["right"] / (c["right"] + c["wrong"])
        c["recall"] = c["right"] / (c["right"] + c["missed"])
    return {"samples": result, "mistakes": mistakes}
