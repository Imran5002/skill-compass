"""Find skills in job ads written in Swedish and English.

Every skill is a pattern in reference/skills.csv that must stand alone: "Java" does not match inside
"JavaScript", nor "SQL" inside "SQLite". Some names are also ordinary words. "Go", "React" and "Spark"
(a kick in Swedish) only count when another technical skill is named close by.
"""
import csv
import re
from bisect import bisect_right
from functools import lru_cache

from .config import REFERENCE

# Bare words that need company. "Spring Boot", "Apache Spark" or "React.js" are clear on their own.
AMBIGUOUS = {"C", "Go", "R", "Rust", "Swift", "Spring", "React", "react", "Spark", "dbt", "Iceberg", "SAS", "Helm", "RAG", "MCP",
             "cursor", "Cursor", "Dynamics", "dynamics", "Fabric"}
# RAG is also a traffic-light report, MCP an old Microsoft certificate, Fabric a network. These need the right company.
COMPANY = {"RAG": {"ai"}, "MCP": {"ai"}, "Microsoft Fabric": {"data", "analytics"}}
NEAR = 60          # characters either side
# What may not touch a match. Loose on the whole, so "Python/Java", "SQL-databaser" and "React.js" work.
# Single letters and short words are strict, so "C" is not found in "C++", "C#", "R&D" or "C-körkort".
WORD = "0-9A-Za-zåäöÅÄÖéüæøÆØ_"
BEFORE_LOOSE, BEFORE_STRICT = re.compile(f"[{WORD}@]"), re.compile(f"[{WORD}@.&-]")
# Swedish glues words together: "Javautvecklare", "Linuxmiljö", "SQLdatabas"
GLUED = "utveckl|miljö|server|programmer|databas|konsult|arkitekt|specialist|kunskap|plattform|lösning|applikation|kluster"
AFTER_LOOSE, AFTER_STRICT = f"(?:(?![{WORD}+#])|(?={GLUED}))", f"(?![{WORD}+#]|&[{WORD}]|[-.][{WORD}])"
STRICT = {"C", "Go", "R", "Rust", "Swift", "SAS"}
# Phrases that look like a skill and are not
TRAPS = re.compile(r"R\s?[&/]\s?D\b|\bR/3\b|A/C\b|(?:hepatit|vitamin|kategori|category|klass|class|nivå|level|körkort|behörighet)\s+C\b|C-körkort|"
                   r"\bgo[\s-]+(?:to|live|for|the|beyond|further|above)\b|\bGo[\s-]+(?:to|live|for|beyond)\b|"
                   r"\breact\s+(?:to|quickly|on|fast)\b|\bSAS\s+(?:Institute\s+AB|Group|flyg)", re.IGNORECASE)


# Links say where something is, not what the job needs
LINKS = re.compile(r"(?:https?://|www\.)\S+|\S+@\S+")


class Matcher:
    def __init__(self, rows: list[dict]):
        self.names = [r["skill"] for r in rows]
        self.category = {r["skill"]: r["category"] for r in rows}
        self.patterns = []
        for r in rows:
            after, before = (AFTER_STRICT, BEFORE_STRICT) if r["skill"] in STRICT else (AFTER_LOOSE, BEFORE_LOOSE)
            # Case "i" patterns are written in lower case and run on lower-cased text, which is several times
            # faster than IGNORECASE. The character before is checked in Python for the same reason.
            self.patterns.append((r["skill"], r["case"] == "i", before, re.compile(f"(?:{r['pattern']}){after}")))

    def spans(self, text: str) -> dict[str, list[tuple[int, int]]]:
        """Skill -> where it was found, after removing traps and lonely ambiguous names."""
        text = text.replace("İ", "I")      # its lower case is two characters, which would shift every position
        for noise in (LINKS, TRAPS):
            text = noise.sub(lambda m: " " * len(m.group()), text)
        lower, found = text.lower(), {}
        for name, any_case, before, pattern in self.patterns:
            hits = [m.span() for m in pattern.finditer(lower if any_case else text)
                    if m.start() == 0 or not before.match(text, m.start() - 1)]
            if hits:
                found[name] = hits
        def bare(span):
            return text[slice(*span)] in AMBIGUOUS
        firm = [(self.category[name], span) for name, hits in found.items() if self.category[name] != "practice"
                for span in hits if not bare(span)]
        for name in list(found):
            company = COMPANY.get(name)
            around = [span for category, span in firm if company is None or category in company]
            found[name] = [(a, b) for a, b in found[name] if not bare((a, b))
                           or any((y <= a or x >= b) and x - b < NEAR and a - y < NEAR for x, y in around)]
            if not found[name]:
                del found[name]
        return found

    def find(self, text: str) -> list[str]:
        return sorted(self.spans(text))


@lru_cache
def matcher() -> Matcher:
    with open(REFERENCE / "skills.csv", newline="", encoding="utf-8") as f:
        return Matcher(list(csv.DictReader(f)))


# For the AI question, asked of every ad in every trade. "AI" has to be in capitals: in lower case it is
# part of names and web addresses.
AI_CAPITALS = re.compile(f"(?<![{WORD}@.])AI(?![{WORD}])")
AI_PHRASES = re.compile(f"artificiell intelligens|artificial intelligence|maskininlärning|machine learning|chatgpt|copilot|genai|"
                        f"(?<![{WORD}])llm(?:s|er)?(?![{WORD}])")
AI_HINTS = ("artifici", "maskinin", "machine l", "chatgpt", "copilot", "genai", "llm")


HIRING = re.compile(r"ansök|rekryteringsprocess|rekryteringstest|i rekryteringen|urval|(?<!söker )kandidat(?!er med|resa|system)|matchning|"
                    r"anställningsbeslut|beslut om anställning|intervju|personligt brev|\bcv\b|your application|you apply|recruitment process|hiring (?:process|decision)|"
                    r"candidate|interview|screening|selection process", re.IGNORECASE)
SENTENCE_END = re.compile(r"[.!?](?:\s|$)|\n|•")


def ai_sentences(text: str) -> list[str]:
    """Every sentence that mentions AI."""
    places = [m.start() for m in AI_CAPITALS.finditer(text)] if "AI" in text else []
    lower = text.lower()
    if len(lower) == len(text) and any(h in lower for h in AI_HINTS):
        places += [m.start() for m in AI_PHRASES.finditer(lower)]
    if not places:
        return []
    ends = [0, *(m.end() for m in SENTENCE_END.finditer(text)), len(text)]
    return [text[ends[i - 1]:ends[i]] for i in sorted({max(1, bisect_right(ends, p)) for p in places}) if i < len(ends)]


def ai_talk(text: str) -> str | None:
    """None: no word about AI. "hiring": only about how people are recruited, such as "AI may be used to sort applications".
    "work": anything else, from the job itself to the company's sales talk."""
    sentences = ai_sentences(text)
    if not sentences:
        return None
    return "hiring" if all(HIRING.search(s) for s in sentences) else "work"
