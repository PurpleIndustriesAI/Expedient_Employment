"""Editorial checks for applicant prose, never a source evidence editor."""
import re

VERSION = "1.0"
RULES = (
    "Write applicant narratives in first person and resume bullets with action verbs.",
    "Use no discretionary hyphens, en dashes or em dashes in authored prose.",
    "Preserve exact technical identifiers, contact details, required disclosures and verified facts.",
    "State verified education positively; keep optional deficit commentary in private review.",
    "Never imply a degree, credential, eligibility or achievement not supported by evidence.",
)
DASH = r"[-\u00ad\u2010-\u2015\u2212\ufe58\ufe63\uff0d]"
EXACT = re.compile(r"https?://[^\s<>]+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?<!\w)(?:\+?\d{1,3}[- ])?\(?\d{3}\)?[- ]\d{3}-\d{4}(?!\w)|\b(?=[A-Z0-9-]*[A-Z])(?=[A-Z0-9-]*\d)[A-Z0-9]+(?:-[A-Z0-9]+)+\b")
POV = re.compile(r"\b(?:the |this )?(?:owner|requester|user|candidate|applicant) (?:reported|said|stated|confirmed|asked|claims?|has|is|was|worked|developed|built|managed|led|completed)\b", re.I)
EDUCATION = re.compile(r"\b(?:did not graduate|didn't graduate|no degree|did not earn a degree|degree not completed)\b", re.I)
COMPOUNDS = ("hands-on", "end-to-end", "cross-functional", "high-volume", "full-time", "part-time", "customer-facing", "real-time", "on-site", "cloud-based", "role-specific", "self-paced", "results-driven", "detail-oriented", "problem-solving", "well-documented")
def segments(text, protected_terms=()):
    terms = [t for t in protected_terms if isinstance(t, str) and 0 < len(t) <= 100 and "\n" not in t][:200]
    pattern = EXACT.pattern
    if terms:
        pattern += "|" + "|".join(r"(?<!\w)" + re.escape(t) + r"(?!\w)" for t in sorted(terms, key=len, reverse=True))
    end = 0
    for match in re.finditer(pattern, text):
        yield False, text[end:match.start()]
        yield True, match.group()
        end = match.end()
    yield False, text[end:]
def prepare_prose(text, protected_terms=()):
    def clean(value):
        value = re.sub(r"\b(\d{4})\s*"+DASH+r"\s*(\d{4}|Present)\b", r"\1 to \2", value, flags=re.I)
        for phrase in COMPOUNDS:
            value = re.sub(r"\b"+re.escape(phrase)+r"\b", lambda m: m.group().replace("-", " "), value, flags=re.I)
        return value
    return "".join(part if exact else clean(part) for exact, part in segments(str(text), protected_terms))
def audit_prose(text, protected_terms=()):
    visible = " ".join(part for exact, part in segments(str(text), protected_terms) if not exact)
    findings = []
    for code, pattern in (("discretionary-dash", DASH), ("detached-perspective", POV), ("education-deficit", EDUCATION)):
        if re.search(pattern, visible):
            findings.append(code)
    return {"version": VERSION, "findings": findings, "blocked": bool(findings)}
def policy_record():
    return {"version": VERSION, "rules": list(RULES), "required_human_review": True, "source_unchanged": True}
