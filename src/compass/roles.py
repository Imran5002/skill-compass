"""Sort ads into the roles people search for, from the headline and the agency's occupation label."""
import re

# First match wins, so narrow roles come before broad ones
ROLES = [
    ("Data Engineer", r"data\s?engineer|(?<!och )data\s?ingenj|big data|etl[\s-]|data\s?platform|dataplattform|analytics engineer|"
                      r"data warehouse|datalager|bi[\s-](?:utvecklare|developer)|databricks|snowflake"),
    ("ML / AI Engineer", r"(?:machine learning|ml|ai|mlops|genai|llm)[\s/-]*(?:ops\s)?(?:engineer|ingenj|utvecklare|developer|architect|arkitekt|specialist)|"
                         r"maskininlärning"),
    ("Data Scientist", r"data\s?scien"),
    ("Data Analyst", r"data\s?anal[yi]|bi[\s-]?anal[yi]|business intelligence|insights? analyst|power bi|(?:web|digital|product)\s?analyst|webbanaly"),
    ("DevOps / Cloud", r"dev\s?(?:sec)?ops|site reliability|\bsre\b|cloud|moln|platform engineer|plattformsingenj|kubernetes"),
    ("Security", r"security|säkerhet|cyber|penetration|\bsoc\b"),
    ("Mobile", r"\bios\b|android|mobil(?:e|app)?[\s-]?(?:utveck|develop)|apputveck"),
    ("Embedded", r"embedded|inbyggd|firmware|fpga"),
    ("Full-stack", r"full\s?-?stack"),
    ("Frontend", r"front\s?-?end|react|angular|webbutveck|web\s?develop"),
    ("Backend", r"back\s?-?end|java\b|\.net|c#|python|golang|php|node"),
    ("Test / QA", r"\btest|quality assurance|\bqa\b"),
    ("Software Developer", r"utvecklare|developer|programmer|software|mjukvar|systemutveck|engineer"),
    ("IT Support / Operations", r"support|helpdesk|service\s?desk|it-tekniker|tekniker"),
]
COMPILED = [(name, re.compile(p, re.IGNORECASE)) for name, p in ROLES]
FROM_OCCUPATION = {
    "Devops utvecklare": "DevOps / Cloud", "Molntekniker/Cloudutvecklare": "DevOps / Cloud",
    "Backend-utvecklare": "Backend", "Frontend-utvecklare": "Frontend", "Fullstack-utvecklare": "Full-stack",
    "Mobilutvecklare/Apputvecklare": "Mobile", "Helpdesktekniker/Supporttekniker": "IT Support / Operations",
}
# "Data" and "analyst" also appear far outside tech, so these roles are accepted in any field; the rest only in IT
ANYWHERE = {"Data Engineer", "ML / AI Engineer", "Data Scientist", "Data Analyst"}


# University posts are about research and teaching. "Online data analyst" is paid-per-task map checking, advertised
# hundreds of times. Neither says anything about the skills that companies hire for.
RESEARCH = re.compile(r"doktorand|postdok|post-?doc|professor|lektor|adjunkt|amanuens|\bph\.?d\b|doctoral|lecturer|forskare", re.IGNORECASE)
CROWD_WORK = re.compile(r"online data analyst|online data annotat|dataanalytiker på nätet", re.IGNORECASE)


def role(headline: str, occupation: str | None, in_it: bool) -> str | None:
    if CROWD_WORK.search(headline):
        return None
    if RESEARCH.search(headline):
        return "Research" if in_it else None
    for name, pattern in COMPILED:
        if (in_it or name in ANYWHERE) and pattern.search(headline):
            return name
    return FROM_OCCUPATION.get(occupation or "", "Other IT") if in_it else None


JUNIOR = re.compile(r"\bjunior|trainee|graduate|nyexad|nyutexad|\bjr\b|entry[\s-]level|praktik|\bintern\b|internship|studerande|student", re.IGNORECASE)
SENIOR = re.compile(r"\bsenior|\blead\b|principal|\bstaff\b|erfaren|expert|\bsr\b|head of|chef\b", re.IGNORECASE)


def level(headline: str) -> str:
    """Only what the headline says. Most ads do not say, and those stay "open"."""
    junior, senior = JUNIOR.search(headline), SENIOR.search(headline)
    return "open" if bool(junior) == bool(senior) else "junior" if junior else "senior"
