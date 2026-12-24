"""compass <command>. Every step can be run again safely."""
import argparse
import json
import multiprocessing
import os
import shutil

from .config import DOCS, LAKE, LANDING, ROOT


def say(x) -> None:
    print(json.dumps(x) if isinstance(x, dict) else x, flush=True)


def fetch_and_extract(period: str) -> dict:
    from .download import download
    from .extract import extract
    source = download(period) if not os.environ.get("COMPASS_OFFLINE") else {"bytes": (LANDING / f"{period}.zip").stat().st_size}
    done = LAKE / "ads" / f"{period}.json"
    if done.exists() and json.loads(done.read_text()).get("bytes") == source["bytes"]:
        return {"period": period, "status": "already done"}
    stats = extract(period) | {"bytes": source["bytes"]}
    done.write_text(json.dumps(stats))
    return stats


def periods_from(text: str) -> list[str]:
    if text != "all":
        return [p.strip() for p in text.split(",") if p.strip()]
    from .download import available
    return available()


def copy_page() -> None:
    """Put the page next to the data when the site folder is not docs/, as in Docker."""
    if DOCS.resolve() != (ROOT / "docs").resolve():
        DOCS.mkdir(parents=True, exist_ok=True)
        for name in ("index.html", "app.js", "chart.js"):
            shutil.copy(ROOT / "docs" / name, DOCS / name)


def run(periods: str, workers: int, live: bool) -> None:
    from .export import export, export_open
    from .live import refresh
    from .warehouse import build
    copy_page()
    with multiprocessing.get_context("spawn").Pool(workers) as pool:
        for result in pool.imap_unordered(fetch_and_extract, periods_from(periods)):
            say(result)
    if live:
        say("Fetching the jobs that are open now. The first time takes 10 to 15 minutes")
        say(refresh())
    build()
    say(export())
    say(export_open())


def main() -> None:
    parser = argparse.ArgumentParser(prog="compass", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="everything: download, extract, dbt, dashboard")
    p.add_argument("--periods", default=os.environ.get("COMPASS_PERIODS", "all"), help='"all" or for example "2026-Q2,2026-Q3"')
    p.add_argument("--workers", type=int, default=int(os.environ.get("COMPASS_WORKERS", 0)) or min(4, os.cpu_count() or 1))
    p.add_argument("--live", action="store_true", default=os.environ.get("COMPASS_LIVE", "") == "1", help="also fetch the jobs open now")
    sub.add_parser("open", help="refresh only the jobs open now")
    sub.add_parser("report", help="write the dashboard files again from the warehouse")
    sub.add_parser("evaluate", help="compare the rules with the hand-labelled ads")
    sub.add_parser("sample", help="make a small invented data set for tests")
    args = parser.parse_args()
    if args.command == "run":
        run(args.periods, args.workers, args.live)
    elif args.command == "open":
        from .export import export_open
        from .live import refresh
        from .warehouse import build
        say(refresh())
        build("read_skills open_jobs")
        say(export_open())
    elif args.command == "report":
        from .export import export, export_open
        say(export())
        say(export_open())
    elif args.command == "evaluate":
        from .evaluate import evaluate
        say(json.dumps(evaluate(), indent=1))
    elif args.command == "sample":
        from .sample import make
        say(make())


if __name__ == "__main__":
    main()
