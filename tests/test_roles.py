import pytest

from compass.roles import level, role


@pytest.mark.parametrize("headline, in_it, expected", [
    ("Senior Data Engineer till Stockholm", True, "Data Engineer"),
    ("Data Engineer", False, "Data Engineer"),
    ("BI-utvecklare", True, "Data Engineer"),
    ("Machine Learning Engineer", True, "ML / AI Engineer"),
    ("Dataanalytiker", False, "Data Analyst"),
    ("Online Data Analyst - Norwegian", True, None),
    ("Doktorand i maskininlärning", True, "Research"),
    ("Doktorand i maskininlärning", False, None),
    ("Amanuens till Institutionen för datavetenskap", False, None),
    ("Backendutvecklare", True, "Backend"),
    ("Säkerhetsvakt", False, None),
    ("Kravanalytiker", True, "Other IT"),
])
def test_role(headline, in_it, expected):
    assert role(headline, None, in_it) == expected


@pytest.mark.parametrize("headline, expected", [("Junior Data Engineer", "junior"), ("Senior utvecklare", "senior"), ("Data Engineer", "open"),
                                               ("Junior/Senior utvecklare", "open")])
def test_level(headline, expected):
    assert level(headline) == expected
