"""Invented job ads in the agency's file format, for tests and CI. No real ad, person or company is in here."""
import json
import random
import zipfile
from datetime import date, timedelta
from pathlib import Path

from .config import LANDING

KITS = {
    "Data Engineer": ["Python", "SQL", "Airflow", "Spark", "dbt", "Snowflake", "Azure", "Docker", "Kafka"],
    "Java-utvecklare": ["Java", "Spring Boot", "Kubernetes", "Docker", "PostgreSQL", "AWS", "CI/CD"],
    "Frontend Developer": ["React", "TypeScript", "JavaScript", "HTML5", "Figma", "GraphQL"],
    "AI Engineer": ["Python", "PyTorch", "LLM", "RAG", "Azure", "machine learning"],
}
OTHER = [("Sjuksköterska", "Hälso- och sjukvård"), ("Lagerarbetare", "Transport, distribution, lager"), ("Lärare", "Pedagogik")]


def ad(rng: random.Random, number: int, day: date) -> dict:
    tech = rng.random() < 0.4
    company = f"Exempelbolaget {rng.randrange(40)} AB"
    if tech:
        title = rng.choice(list(KITS))
        skills = rng.sample(KITS[title], rng.randint(2, 6))
        english = rng.random() < 0.4
        text = (f"We are looking for a colleague to join our team. You will work with {', '.join(skills)} and help us build the product. Assignment {number}."
                if english else f"Vi söker en kollega till vårt team. Du arbetar med {', '.join(skills)} och är med och bygger produkten. Uppdrag {number}.")
        field = "Data/IT"
    else:
        title, field = rng.choice(OTHER)
        text = f"Vi söker dig som vill arbeta hos oss i avdelning {number}. Du är noggrann och tycker om att arbeta med människor."
        if rng.random() < 0.1:
            text += " Vi kan använda AI som stöd i rekryteringsprocessen."
    level = rng.choice(["", "", "Junior ", "Senior "]) if tech else ""
    label = lambda x: {"concept_id": "x", "label": x, "legacy_ams_taxonomy_id": "1"}      # noqa: E731
    return {"id": str(number), "headline": level + title, "description": {"text": text}, "number_of_vacancies": 1,
            "employer": {"name": company, "phone_number": "000-000 00 00", "email": "person@example.com"},
            "application_contacts": [{"name": "Exempel Person"}], "occupation": label("Mjukvaruutvecklare" if tech else title),
            "occupation_group": label("x"), "occupation_field": label(field), "publication_date": f"{day}T00:00:00",
            "workplace_address": {"region": "Stockholms län"}, "removed": False}


def make(landing: Path = LANDING, per_day: int = 8, seed: int = 1) -> dict:
    rng, number, made = random.Random(seed), 0, {}
    landing.mkdir(parents=True, exist_ok=True)
    for year in (2024, 2025):
        ads, day = [], date(year, 1, 1)
        while day.year == year:
            for _ in range(per_day):
                number += 1
                ads.append(ad(rng, number, day))
                if rng.random() < 0.2:      # the same ad again under a new number
                    number += 1
                    ads.append({**ads[-1], "id": str(number), "publication_date": f"{min(day + timedelta(days=20), date(year, 12, 31))}T00:00:00"})
            day += timedelta(days=1)
        with zipfile.ZipFile(landing / f"{year}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(f"{year}.jsonl", "\n".join(json.dumps(a, ensure_ascii=False) for a in ads) + "\n")
        made[str(year)] = len(ads)
    return made
