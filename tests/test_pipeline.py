"""The whole pipeline on invented ads."""
import json
import os
import subprocess
import sys

import duckdb
import pytest

from compass.export import next_skills


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    folder = tmp_path_factory.mktemp("run")
    env = os.environ | {"COMPASS_DATA_DIR": str(folder), "COMPASS_SITE_DIR": str(folder / "site"), "COMPASS_OFFLINE": "1", "COMPASS_LIVE": "0"}
    for command in (["sample"], ["run", "--periods", "2024,2025", "--workers", "2"]):
        subprocess.run([sys.executable, "-m", "compass.cli", *command], env=env, check=True)
    return folder


def test_every_ad_is_a_job_or_a_copy(result):
    db = duckdb.connect(str(result / "compass.duckdb"), read_only=True)
    ads, jobs, copies = (db.execute(q).fetchone()[0] for q in ("select count(*) from stg_ads", "select count(*) from stg_jobs", "select sum(copies) from stg_jobs"))
    assert ads == copies and jobs < ads


def test_shares_can_be_counted_by_hand(result):
    db = duckdb.connect(str(result / "compass.duckdb"), read_only=True)
    share = db.execute("select share from skill_quarter where quarter = '2025-01-01' and role = 'Data Engineer' and skill = 'Kafka'").fetchone()[0]
    by_hand = db.execute("""select avg(list_contains(skills, 'Kafka')::int) from stg_jobs
        where role = 'Data Engineer' and month between '2025-01-01' and '2025-03-01'""").fetchone()[0]
    assert share == pytest.approx(by_hand)


def test_dashboard_file(result):
    text = (result / "site/data.js").read_text(encoding="utf-8")
    data = json.loads(text.removeprefix("window.DATA=").rstrip(";\n"))
    assert {"Data Engineer", "Frontend"} <= set(data["roles"])
    assert all(len(job) >= 5 for job in data["jobs_12m"])
    assert "@" not in text and (result / "site/index.html").exists()


def test_next_skill():
    jobs = [[0, 0, 0, 1, 2], [0, 0, 0, 1, 3], [0, 0, 0, 1, 2, 3, 4, 5]]
    match, gain = next_skills(jobs, {1}, need=0.6)
    assert match == 0
    assert gain == {2: 1, 3: 1}
    assert next_skills(jobs, {1, 2}, need=0.6) == (1, {3: 2, 4: 1, 5: 1})
