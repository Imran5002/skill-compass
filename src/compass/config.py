"""Paths and the list of source files."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("COMPASS_DATA_DIR", ROOT / "data"))
LANDING, LAKE = DATA / "landing", DATA / "lake"
WAREHOUSE = DATA / "compass.duckdb"
REFERENCE = ROOT / "reference"
DOCS = Path(os.environ.get("COMPASS_SITE_DIR", ROOT / "docs"))
DBT = ROOT / "dbt"

HISTORY_URL = "https://data.arbetsformedlingen.se/annonser/historiska"
API_URL = "https://jobstream.api.jobtechdev.se"
FIRST_YEAR = 2019
