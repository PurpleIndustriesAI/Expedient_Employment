"""English prose for employer documents. Keep source evidence and form answers intact."""

from __future__ import annotations

import re

_DASH = r"[-\u2010-\u2015\u2212\ufe58\ufe63\uff0d]"
_MONTH = (
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
    r"Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)
_DATE = r"\b\d{4}-(?:0[1-9]|1[012])(?:-[0-3]\d)?(?!\d)"
_HELD_DATE = r"\ue000d\d+\ue001"
_RANGE = re.compile(
    rf"(\d[%kKmM]?|\b{_MONTH}\.?|\b[ap]\.?m\.?|{_HELD_DATE})\s*{_DASH}\s*"
    rf"(?=[$€£]?\d|{_MONTH}\b|present\b|current\b|now\b|{_HELD_DATE})", re.I,
)
_LITERAL = (
    r"(?i:https?://|www\.)[^\s<>]+|(?<![\w.+%-])[\w.+%-]+@[\w.-]+\.\w+"
    rf"|{_DATE}"
    r"|(?:\+?1[ .-]?)?(?:\(\d{3}\)|\b\d{3})[ .-]?\d{3}-\d{4}\b"
    r"|\b[A-Z]{2,8}-\d{2,6}\b"
)

# Omit the whole claim whenever removing a caveat could imply a credential.
_EDUCATION_NOTE = (
    r"(?:incomplete degree|no (?:college )?degree(?: (?:earned|awarded|completed))?|without (?:a )?degree|"
    r"(?:did not|didn['’]t|never) (?:graduate|complete (?:the )?(?:degree|program))|"
    r"(?:degree |program )(?:incomplete|unfinished)|(?:degree |program )?not (?:yet )?(?:earned|awarded|completed)|"
    r"(?:degree|graduated|completed)\s*:\s*(?:no|false)|not a (?:certification|degree)|never finished|did not finish|never graduated)"
)
_QUALIFIER = rf"(?:{_EDUCATION_NOTE}|unfinished|incomplete)"
_SUFFIX = re.compile(
    rf"(?:\(\s*{_QUALIFIER}\s*\)|\[\s*{_QUALIFIER}\s*\]|(?:[,;|]|{_DASH})\s*{_QUALIFIER})"
    r"\s*(?=[.]?$)", re.I,
)
_ATTENDANCE = re.compile(
    r"\b(?:course\s*work|courses?|studied|studies|attended|classes)\b|"
    r"\b(?:college|university|school|institute|academy)$", re.I,
)
_CREDENTIAL = re.compile(
    r"\b(?:degree|bachelor|master|associate|doctorate|diploma|certificate|certification|"
    r"[mb]\.?\s?(?:[sa]|sc|ba)|a\.?a|a\.s|ph\.?d|jd|ged)\b|(?-i:\bAS\b)", re.I,
)
_PRIVATE = re.compile(
    rf"\b(?:{_EDUCATION_NOTE}|not a graduate|non[- ]?graduate|"
    r"(?:did not|didn['’]t|never) (?:finish|complete|earn|obtain|receive)|"
    r"(?:not (?:yet )?|un)(?:certified|licensed|qualified|verified)|"
    r"no (?:[a-z]+ ){1,3}experience|failed (?:the )?exam|not a (?:certification|degree|credential)|"
    r"(?:no|without|limited|insufficient|little|lack(?:s|ing)?(?: of)?|"
    r"(?:do not|does not|don['’]t|doesn['’]t) (?:have|hold|possess)) "
    r"(?:(?:a|an|any|work|relevant|direct|formal|professional|prior|required|documented|college|"
    r"hands on|four year|4 year|bachelor['’]?s|master['’]?s) )*"
    r"(?:experience|training|qualifications?|background|education|degree|diploma|certification|credentials?)|"
    r"(?:internal|private|reviewer|editorial) notes?|(?:needs?|requires?) verification|"
    r"not (?:yet )?(?:an? )?(?:expert|good fit)|not meet (?:all|every|the) requirements?|"
    r"^(?:incomplete|unfinished)$|"
    r"verification (?:pending|required)|missing (?:evidence|skills?|qualifications?)|"
    r"not (?:provided|documented|confirmed)|no evidence)\b|"
    r"^(?:internal review|private review|review notes?|gaps?|missing qualifications|needs review)\s*(?::|$)", re.I,
)
_REPHRASE = (
    (r"start-,\s*mid-,\s*(?:and )?end-of-shift briefings", "briefings at the start, midpoint and end of each shift"),
    (r"multi-site ((?:commercial )?security operations)", r"\1 across multiple sites"),
    (r"management-approved process improvements", "process improvements approved by management"),
    (r"fire-life safety", "fire and life safety"),
    (r"new-guard training", "training for new guards"),
    (r"quality-check incident reports", "review incident reports for accuracy"),
    (r"on-site", "onsite"),
    (r"Excel \(basic\)", "Excel fundamentals"),
)


def _line(text: str) -> str:
    line = re.sub(r"[\[(]\s*(?:work\s*)?site\s*[\])]", "", text, flags=re.I)
    line = re.sub(r"(?<=\S)[ \t]{2,}", " ", line).rstrip()
    if re.search(r"\s{2,}|[^\S ]", line):
        line = " ".join(line.split())
    head = _SUFFIX.sub("", line).rstrip()
    if head != line and (not _ATTENDANCE.search(head) or _CREDENTIAL.search(head)):
        return ""
    if head != line:
        head = re.sub(r"\|\s*[Cc]ollege coursework\b", "| Coursework", head)
    check = re.sub(_DASH, " ", head)
    if _PRIVATE.search(" ".join(check.split())) or not re.search(r"\w", head):
        return ""
    line = head.removesuffix(" .") + "." if head.endswith(" .") else head

    line = re.sub(rf"^(\s*){_DASH}\s+", r"\1• ", line)
    line = _RANGE.sub(r"\1 to ", line)
    line = re.sub(rf"(?<![^\s(])([$€£]?){_DASH}(?=[$€£]?\d)", r"minus \1", line)
    line = re.sub(r"(?<=\S)(?:\s*(?:[–—―]|--+)\s*|\s+-\s+)(?=\S)", ", ", line)
    line = re.sub(_DASH, "-", line)
    for phrase, replacement in _REPHRASE:
        def rewrite(match: re.Match[str]) -> str:
            value = match.expand(replacement)
            return value[0].upper() + value[1:] if match[0][0].isupper() else value
        line = re.sub(rf"\b{phrase}(?!\w)", rewrite, line, flags=re.I)
    return re.sub(r"-+", " ", line).rstrip()


def withheld_credential(previous: str, following: str) -> bool:
    """A separate qualification must travel with the claim that it limits."""
    note = " ".join(following.split()).strip(" •*()[]|,.;:")
    return bool(_CREDENTIAL.search(previous) and re.fullmatch(
        rf"(?:I |candidate )?{_QUALIFIER}", note, re.I
    ))


def candidate_prose(text: str, *, exact: tuple[str, ...] = ()) -> str:
    """Render narrative fields. Skip empty results and keep all originals for review.

    Supply exact names, identifiers or quotations from the source in exact.
    Never apply this to structured disclosures, form answers or markup.
    """
    terms = {v for v in exact if v and "\n" not in v and "\r" not in v and re.search(_DASH, v)}
    patterns = [r"\ue000", _LITERAL]
    for term in sorted(terms, key=len, reverse=True):
        patterns.append(rf"(?<!\w){re.escape(term)}(?!\w)")
    values: list[str] = []

    def hold(match: re.Match[str]) -> str:
        values.append(match[0])
        kind = "d" if re.fullmatch(_DATE, match[0]) else "v"
        return f"\ue000{kind}{len(values) - 1}\ue001"

    # Reserve the marker itself so user text can never address another literal.
    masked = re.sub("|".join(patterns), hold, text).replace("\u00ad", "")
    output: list[str] = []
    last = None
    private = False
    for part in masked.splitlines(keepends=True):
        raw = part.rstrip("\r\n")
        check = " ".join(raw.split())
        if re.match(r"^(?:[•*] )?(?:(?:private|internal|reviewer|editorial|review) (?:notes?|review)|gap analysis)\s*(?::|$)", check, re.I):
            private = True
        if private:
            if not check:
                private = False
            continue
        if last is not None and withheld_credential(output[last], check):
            output[last] = ""
            last = None
            continue
        clean = _line(raw) if raw.strip() else raw
        if clean or not raw.strip():
            if clean.strip():
                last = len(output)
            output.append(clean + part[len(raw):])
    return re.sub(r"\ue000[dv](\d+)\ue001", lambda m: values[int(m[1])], "".join(output))
