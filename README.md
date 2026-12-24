# Skill Compass

**Pick the tech skills you have. See how many jobs you match, and which skill opens the most new ones.**

[Open the dashboard](https://imran5002.github.io/skill-compass/) · [All results](docs/results.md)

![Skill Compass dashboard](docs/screenshot.png)

A data platform that reads 5.7 million Swedish job ads (36 GB of JSON, 2019 to 2026), finds 124 tech skills in the text, and keeps the list of open jobs up to date from a live API.

## What it found

- **Python and SQL alone are not enough for a data engineer.** They cover half of the named skills in 3% of data engineer ads (no "senior" in the title, last 12 months). Five more skills take that to 50%: data modelling, data warehousing, ETL, Azure and Databricks.
- **Data modelling is the fastest climber** in data engineer ads: 36% to 49% in one year. Databricks went from 2% in 2019 to 25%.
- **AI is talked about more than it is asked for.** In the third quarter of 2026, 20% of tech ads mentioned AI and 9% named an AI skill. In transport and warehouse ads, more than a third of the AI mentions are only about recruiting, such as advice on using AI for the application letter.
- **Many ads are copies.** 5.7 million ads are 3.7 million different jobs. One tech job was posted 2,296 times in 2022.

## How it works

```mermaid
flowchart LR
    A[Yearly files<br/>7 GB zipped] -->|resume, size check| B[Extract<br/>skills, role, AI talk]
    C[Live API<br/>snapshot, then changes] --> B
    B -->|no personal data| D[(Parquet)]
    D --> E[dbt on DuckDB<br/>copies out, 14 models]
    E --> F[Dashboard<br/>static, GitHub Pages]
    G[Dagster<br/>a partition per file] -.-> B
    G -.-> E
```

| Part | What it does |
| --- | --- |
| `src/compass/download.py` | Fetches the files, continues after a break, notices new quarters |
| `src/compass/extract.py` | Streams each zip line by line, handles three file formats, checks every file before it is used |
| `src/compass/skills.py`, `reference/skills.csv` | Finds skills in Swedish and English. "Go", "R" or "Spark" count only next to another tech term |
| `src/compass/live.py` | One snapshot of all open ads, then only new, changed and removed ones |
| `dbt/` | Removes copies, builds shares, trends, skill pairs and AI figures, with data tests |
| `src/compass/orchestration.py` | Dagster assets, a daily schedule and a sensor for new files |
| `docs/` | The dashboard. The matching runs in the browser on 11,000 recent jobs |

## Run it

With Docker:

```
docker compose up -d --build
```

- Dashboard: http://localhost:8080
- Dagster: http://localhost:3000 (starts after the first run)

This loads the three quarters of 2026, a 600 MB download. For everything since 2019 (7 GB), set `COMPASS_PERIODS=all` first. `COMPASS_LIVE=1` also fetches the jobs open now.

Without Docker, on Python 3.12:

```
pip install -e ".[dagster,dev]"
compass run --live
pytest
```

## How good is the skill detection?

I tested the rules on 62 randomly chosen ads: 48 tech ads and 14 data and AI ads. The skills in them were labelled by reading the ads, with help from an AI assistant, before the rules were run.

| | Found skills that were right | Real skills that were found |
| --- | ---: | ---: |
| First run, rules not adjusted to these ads | 99% | 88% |
| After fixing what the first run showed | 99% | 98% |

The first row is the fair test. The second row uses the same ads that the fixes came from, so expect new ads to land in between. Labels are in `reference/labels.csv`, and `compass evaluate` repeats the second row.

## Limits

- **Sweden only.** Not Finland, not Europe.
- **One job board.** Many jobs are never advertised on the public employment service's board, and its mix of employers can change over the years.
- **A named skill is not always a must.** Ads rarely separate the two in a way a program can read, so each named skill counts the same.
- **Roles come from the job title.** An unclear title ends up under "Other IT".
- **AI small print is found by simple word rules** and is a rough figure. In a small sample about four in five were right.
- **Copies** are found when the text is the same apart from numbers and punctuation. Rewritten ads count as new jobs.

## Data and privacy

Job ads by [Arbetsförmedlingen](https://data.arbetsformedlingen.se/), the Swedish Public Employment Service, published under CC0. Ads often name a contact person. The tables and the dashboard hold no names, phone numbers, e-mail addresses or ad text, and a test checks that. Only the downloaded source files, which stay on your own disk, contain them.

Code: [MIT](LICENSE).
