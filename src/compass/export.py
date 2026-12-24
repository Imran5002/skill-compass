"""Write the files behind the dashboard and docs/results.md, straight from the warehouse."""
import json
from pathlib import Path

import duckdb

from .config import DOCS, LAKE, WAREHOUSE

LEVELS = ["open", "junior", "senior"]


def show(x, sign="") -> str:
    return "–" if x is None else f"{x:{sign}.1f}%"


def share(part, whole) -> str:
    return show(100 * part / whole)


def packed(jobs: list[tuple], roles: list[str], skill_no: dict[str, int]) -> list[list[int]]:
    """One short list per job: role, English or not, level, then the skill numbers. Small enough to send to a browser."""
    return [[roles.index(role), int(lang == "en"), LEVELS.index(level), *(skill_no[s] for s in skills)] for role, lang, level, skills in jobs]


def collect(warehouse: Path = WAREHOUSE) -> dict:
    db = duckdb.connect(str(warehouse), read_only=True)
    rows = lambda sql: db.execute(sql).fetchall()      # noqa: E731
    roles = [r for r, in rows("select role from recent_jobs group by role order by count(*) desc, role")]
    skills = rows("select skill, category from read_skills")
    skill_no = {s: i for i, (s, _) in enumerate(skills)}
    quarters = [q for q, in rows("select distinct quarter from skill_quarter order by 1")]
    trend = {}
    for role, skill, shares in rows("""
            select role, skill, list(round(100 * share, 2) order by quarter)
            from skill_quarter group by role, skill having sum(with_skill) >= 20 order by role, skill"""):
        if len(shares) == len(quarters):      # a role with an empty quarter has no fair line
            trend.setdefault(role, {})[skill_no[skill]] = shares
    change = [[role, skill_no[s], n, jobs, a, b, c, m] for role, s, n, jobs, a, b, c, m in rows("""
        select role, skill, now_n::int, now_jobs::int, round(100 * share_now, 2), round(100 * share_before, 2),
            round(100 * share_2019, 2), round(100 * change_margin, 2) from skill_change where now_n >= 5 or before_n >= 5 order by role, now_n desc, skill""")]
    first, last = rows("select min(month), max(month) from stg_jobs")[0]
    return {
        "from": f"{first:%Y-%m}", "to": f"{last:%Y-%m}", 
        "ads": rows("select count(*) from stg_ads")[0][0], "jobs": rows("select count(*) from stg_jobs")[0][0],
        "tech_jobs": rows("select count(*) from stg_jobs where role is not null")[0][0],
        "roles": roles, "skills": [s for s, _ in skills], "category": [c for _, c in skills],
        "quarters": [f"{q.year} Q{(q.month + 2) // 3}" for q in quarters], "trend": trend, "change": change,
        "jobs_12m": packed(rows("select role, language, level, skills from recent_jobs order by ad_id"), roles, skill_no),
        "pairs": [[skill_no[a], skill_no[b], n, round(lift, 2)] for a, b, n, lift in
                  rows("select skill_a, skill_b, together, lift from skill_pairs order by together desc, skill_a, skill_b")],
        "ai": [[scope, f"{m:%Y-%m}", *rest] for scope, m, *rest in
               rows("select scope, month, jobs, mentions, small_print, asks_skill, ai_jobs from ai_month order by scope, month")],
        "ai_field": [list(r) for r in rows("""select field, jobs, mentions, small_print from ai_field
            where year = (select max(year) from ai_field) and jobs >= 300 order by mentions / jobs desc""")],
        "reposts": [list(map(int, r)) for r in rows("select year, jobs, ads, jobs_with_10_copies, most_copies from reposts order by year")],
    }


def next_skills(jobs: list[list[int]], have: set[int], need: float = 0.6) -> tuple[int, dict[int, int]]:
    """How many jobs name enough of these skills, and how many more would with one skill added. The page runs the same rule."""
    match, gain = 0, {}
    for job in jobs:
        wanted = job[3:]
        known = sum(s in have for s in wanted)
        if known >= need * len(wanted):
            match += 1
        elif known + 1 >= need * len(wanted):
            for s in wanted:
                if s not in have:
                    gain[s] = gain.get(s, 0) + 1
    return match, gain


def report(d: dict) -> str:
    names, by = d["skills"], {}
    for role, s, n, jobs, now, before, first, margin in d["change"]:
        by.setdefault(role, []).append((names[s], n, jobs, now, before, first, margin))
    out = [f"# Results\n\nWritten by `compass report`. {d['ads']:,} job ads from {d['from']} to {d['to']}, {d['jobs']:,} different jobs, "
           f"{d['tech_jobs']:,} of them in tech.\n"]
    for role in ("Data Engineer", "Data Analyst"):
        if role in by:
            out += [f"\n## {role}: most named skills, last 12 months\n\nFrom {by[role][0][2]:,} jobs.\n",
                    "| Skill | Now | Year before | 2019 | Change in a year |", "| --- | ---: | ---: | ---: | --- |"]
            for s, _, _, now, before, first, margin in by[role][:15]:
                step = "–" if before is None else f"{now - before:+.1f} points" + ("" if abs(now - before) > margin else " (within chance)")
                out.append(f"| {s} | {show(now)} | {show(before)} | {show(first)} | {step} |")
    movers = [r for r in by["All tech"] if r[5] is not None and (r[3] >= 1 or r[5] >= 1)]
    for title, order in (("Biggest rises since 2019", -1), ("Biggest falls since 2019", 1)):
        out += [f"\n## {title}, all tech jobs\n", "| Skill | 2019 | Last 12 months |", "| --- | ---: | ---: |"]
        out += [f"| {s} | {show(first)} | {show(now)} |" for s, _, _, now, _, first, _ in sorted(movers, key=lambda r: order * (r[3] - r[5]))[:10]]
    years = {}
    for scope, month, *numbers in d["ai"]:
        total = years.setdefault((scope, month[:4]), [0] * 5)
        years[scope, month[:4]] = [a + b for a, b in zip(total, numbers, strict=True)]
    out += ["\n## AI: talk and work\n", "| Jobs | Year | Mention AI | Only in the small print about recruiting | Name an AI skill | AI in the headline |",
            "| --- | --- | ---: | ---: | ---: | ---: |"]
    for (scope, year), (jobs, mentions, small, asks, ai_jobs) in years.items():
        if scope != "All jobs":
            tech = scope == "Tech jobs"
            out.append(f"| {scope} | {year} | {share(mentions, jobs)} | {share(small, jobs)} | "
                       f"{share(asks, jobs) if tech else ''} | {share(ai_jobs, jobs) if tech else ''} |")
    out += ["\n## Copies: tech ads against tech jobs\n", "| Year | Ads | Different jobs | Ads per job | Most copies of one job |", "| --- | ---: | ---: | ---: | ---: |"]
    out += [f"| {y} | {ads:,} | {jobs:,} | {ads / jobs:.2f} | {most:,} |" for y, jobs, ads, _, most in d["reposts"]]
    return "\n".join(out) + "\n"


def write_js(path: Path, name: str, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_text(f"window.{name}=" + json.dumps(value, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    part.replace(path)


def export_open(warehouse: Path = WAREHOUSE, lake: Path = LAKE, docs: Path = DOCS) -> dict:
    """The jobs open now, in a file of their own, so a weekly refresh does not need seven years of history."""
    state_file = lake / "live_state.json"
    if not state_file.exists():
        return {"open": 0}
    db = duckdb.connect(str(warehouse), read_only=True)
    skills = [s for s, in db.execute("select skill from read_skills").fetchall()]
    jobs = db.execute("select role, language, level, skills from open_jobs order by ad_id").fetchall()
    roles = sorted({j[0] for j in jobs})
    write_js(docs / "open.js", "OPEN", {"as_of": json.loads(state_file.read_text())["as_of"][:10], "roles": roles, "skills": skills,
                                        "jobs": packed(jobs, roles, {s: i for i, s in enumerate(skills)})})
    return {"open": len(jobs)}


def export(warehouse: Path = WAREHOUSE, docs: Path = DOCS) -> dict:
    d = collect(warehouse)
    write_js(docs / "data.js", "DATA", d)
    (docs / "results.md").write_text(report(d), encoding="utf-8")
    return {"jobs_12m": len(d["jobs_12m"]), "from": d["from"], "to": d["to"]}
