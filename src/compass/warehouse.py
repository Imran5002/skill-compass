"""Run dbt on the Parquet files."""
import os
import subprocess
import sys
from pathlib import Path

import pyarrow.parquet as pq

from .config import DATA, DBT, LAKE, REFERENCE
from .extract import SCHEMA


def build(select: str | None = None) -> None:
    """Models and tests together, in order. A failed test stops everything that depends on that table."""
    if not (LAKE / "live.parquet").exists():      # the live step is optional
        LAKE.mkdir(parents=True, exist_ok=True)
        pq.write_table(SCHEMA.empty_table(), LAKE / "live.parquet")
    env = {**os.environ, "COMPASS_DATA_DIR": str(DATA), "COMPASS_REFERENCE_DIR": str(REFERENCE)}
    command = [str(Path(sys.executable).with_name("dbt")), "build", "--project-dir", str(DBT), "--profiles-dir", str(DBT),
               "--target-path", str(DATA / "dbt_target"), "--log-path", str(DATA / "dbt_logs"), "--quiet"]
    if select:
        command += ["--select", select]
    if subprocess.run(command, env=env, cwd=DBT).returncode:
        raise RuntimeError("dbt build failed. The messages above say which model or test")
