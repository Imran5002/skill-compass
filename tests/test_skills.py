import pytest

from compass.skills import ai_talk, matcher


@pytest.mark.parametrize("text, expected", [
    ("Du kan Java och JavaScript", {"Java", "JavaScript"}),
    ("Vi söker en Javautvecklare", {"Java"}),
    ("C/C++ och C# på Linuxmiljö", {"C", "C++", "C#", "Linux"}),
    ("SQLite is fine", set()),
    ("Azure DevOps pipelines", {"Azure DevOps"}),
    ("Python, Go or Rust", {"Python", "Go", "Rust"}),
    ("Ready? Go to our website and react fast", set()),
    ("Körkort C krävs", set()),
    ("We do R&D with Python", {"Python"}),
    ("Apache Spark", {"Spark"}),
    ("Bli den Spark vi behöver", set()),
    ("SAP R/3 och Python", {"SAP", "Python"}),
    ("Azure Data Factory eller Fabric", {"Azure", "Azure Data Factory", "Microsoft Fabric"}),
    ("Kod finns på https://github.com/x/java", set()),
    ("mejla anna@python.se", set()),
    ("Vana vid GitHub Copilot", {"AI Coding Tools"}),
    ("Statusrapport enligt RAG i Excel", {"Excel"}),
    ("LLM, RAG and MCP servers", {"LLMs", "RAG", "MCP"}),
    ("T-SQL på SQL Server", {"SQL", "SQL Server"}),
    ("Embedded in our culture", set()),
    ("REST och SOAP API-er", {"REST APIs"}),
])
def test_finds_the_right_skills(text, expected):
    assert set(matcher().find(text)) == expected


def test_a_letter_that_changes_length_in_lower_case_does_not_shift_matches():
    assert matcher().find("İİİ Python") == ["Python"]


@pytest.mark.parametrize("text, expected", [
    ("Vi söker en kock.", None),
    ("Skicka mail till maila@ai.se", None),
    ("Vi kan använda AI som stöd i rekryteringsprocessen.", "hiring"),
    ("Vi bygger AI för sjukvården. Skicka din ansökan i dag.", "work"),
    ("Vi bygger AI för sjukvården. AI läser inte din ansökan.", "work"),
    ("You will work with machine learning", "work"),
])
def test_tells_ai_at_work_from_ai_in_hiring(text, expected):
    assert ai_talk(text) == expected
