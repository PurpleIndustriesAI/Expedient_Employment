"""English prose for employer documents. Keep source evidence and form answers intact."""

from __future__ import annotations

# CANDIDATE-PROSE-A6. Astra source worker; exact served model unavailable.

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
    r"|(?<![\w.-])(?:[\w-]+\.)+[A-Za-z]{2,}/[^\s<>]*"
    rf"|{_DATE}"
    r"|(?:\+?1[ .-]?)?(?:\(\d{3}\)|\b\d{3})[ .-]?\d{3}-\d{4}\b"
    r"|\b(?!(?:AM|PM)-)[A-Z][A-Z0-9]{1,9}-[A-Z]*\d{2,}[\w-]*\b"
)

# Compositional award qualification grammar. One recognizer is used before
# filtering or linking a claim, so a removed caveat cannot orphan an award.
_QUAL_DETERMINER = r"(?:(?:a|an|the|my|this|our|his|her|their|any) )?"
_QUAL_MODIFIERS = r"(?:(?:college|university|undergraduate|graduate|doctoral|professional|technical|formal|current|required|bachelor['’]s|master['’]s|associate['’]s|(?:four|4)[ -]year|high school) ){0,3}"
_QUAL_NOUN = r"(?:certificate(?: of completion)?|certification|degree|diploma|credential|program|licen[cs]e|licensure)s?"
_QUAL_OBJECT = _QUAL_DETERMINER + _QUAL_MODIFIERS + _QUAL_NOUN
_QUAL_SUBJECT = r"(?:(?:I|candidate) )?"
_QUAL_NEGATIVE = r"(?:(?:did|do|does) not|didn['’]t|don['’]t|doesn['’]t|never|failed to)"
_QUAL_VERB = r"(?:earn(?:ed)?|obtain(?:ed)?|receiv(?:e|ed)|complet(?:e|ed)|finish(?:ed)?|hold|held|have|had|possess(?:ed)?|get|got)"
_QUAL_DONE = r"(?:earned|awarded|completed|conferred|issued|received|obtained|finished|granted)"
# A6: normalize known award lifecycle evidence at intake. Unrecognized private
# notes can use an explicit structured qualification relationship instead.
_STATUS_PENDING = r"(?:pending|awaiting (?:issuance|award|confirmation|verification))"
_STATUS_UNISSUED = r"(?:(?:has|have|had) not been (?:issued|awarded|conferred|granted)|(?:is |was )?unissued)"
_STATUS_EXAM = rf"{_QUAL_NEGATIVE} pass (?:{_QUAL_OBJECT} )?exam"
_STATUS_PHRASE = rf"(?:{_QUAL_OBJECT} (?:is )?{_STATUS_PENDING}|{_QUAL_OBJECT} {_STATUS_UNISSUED}|{_STATUS_EXAM})"
_EDUCATION_NOTE = _QUAL_SUBJECT + (
    rf"(?:{_QUAL_NEGATIVE} (?:{_QUAL_VERB} {_QUAL_OBJECT}|graduat(?:e|ed)|finish(?:ed)?\b)|"
    rf"(?:(?:have|has|had) not|haven['’]t|hasn['’]t|hadn['’]t) (?:{_QUAL_DONE} {_QUAL_OBJECT}|graduated|been (?:certified|licensed))|"
    rf"(?:have |has )?no {_QUAL_OBJECT}(?: (?:was )?{_QUAL_DONE})?|without {_QUAL_OBJECT}|"
    rf"{_QUAL_OBJECT} (?:was |is )?(?:(?:never |not (?:yet )?){_QUAL_DONE}|incomplete|unfinished)|"
    rf"(?:incomplete|unfinished) {_QUAL_OBJECT}|(?:(?:am|is|are|was|were) )?not (?:yet )?"
    rf"(?:{_QUAL_DONE} {_QUAL_OBJECT}|(?:a |an )?(?:certified|licensed)|graduated|a graduate|a (?:certification|degree|credential)|{_QUAL_DONE})|"
    rf"(?:degree|graduated|completed)\s*:\s*(?:no|false)|{_STATUS_PHRASE})"
)
_QUALIFIER = rf"(?:{_EDUCATION_NOTE}|unfinished|incomplete)"
_CONTEXT_TAIL = r"(?:\s+(?:from|at|by|in|with|because|due to|as of|to date|yet)\b[^()\[\]\r\n]{0,200})?"
_SUFFIX = re.compile(
    rf"(?:\(\s*{_EDUCATION_NOTE}{_CONTEXT_TAIL}\s*\)|\[\s*{_EDUCATION_NOTE}{_CONTEXT_TAIL}\s*\]|"
    rf"(?:[,;|]|{_DASH})\s*{_EDUCATION_NOTE}{_CONTEXT_TAIL}|"
    rf"\(\s*(?:unfinished|incomplete|pending|unissued)\s*\)|\[\s*(?:unfinished|incomplete|pending|unissued)\s*\]|"
    rf"(?:[,;|]|{_DASH})\s*(?:unfinished|incomplete|pending|unissued))\s*(?=[.]?$)", re.I,
)
_EXPLICIT_QUALIFIER = re.compile(rf"^{_EDUCATION_NOTE}\b", re.I)
_PRIVATE_NOTE_PREFIX = re.compile(r"^(?:private|internal|reviewer|editorial|review) (?:notes?|review)\s*:\s*", re.I)
_CERTIFICATE_WORD = re.compile(r"\b(?:certificate|certification|certified)\b", re.I)
_DEGREE_WORD = re.compile(r"\b(?:degree|bachelor|master|associate|doctorate|[mb]\.?\s?(?:[sa]|sc|ba)|ph\.?d|jd)\b", re.I)
_DEGREE_CONTEXT = re.compile(r"\b(?:degree|graduat\w*|college|university)\b", re.I)
_COLLEGE_CONTEXT = re.compile(r"\b(?:college|university|degree)\b", re.I)
_OCCUPATIONAL_TITLE = re.compile(r"\b(?:master (?:electrician|plumber|mechanic|technician|carpenter|welder)|associate (?:engineer|developer|analyst|technician))\b", re.I)
_HIGH_SCHOOL = re.compile(r"\bhigh school (?:diploma|graduat\w*)\b", re.I)
_ATTENDANCE = re.compile(
    r"\b(?:course\s*work|courses?|studied|studies|attended|classes)\b|"
    r"\b(?:college|university|school|institute|academy)$", re.I,
)
_CREDENTIAL = re.compile(
    r"\b(?:degree|bachelor|master|associate|doctorate|diploma|certificate|certification|certified|credential|licen[cs]e|licensure|licensed|"
    r"[mb]\.?\s?(?:[sa]|sc|ba)|a\.?a|a\.s|ph\.?d|jd|ged)\b|(?-i:\bAS\b)", re.I,
)
_LICENSE_WORD = re.compile(r"\b(?:licen[cs]e|licensure|licensed)\b", re.I)

def _qualification_label(text: str) -> str:
    label = " ".join(text.split()).strip(" •*()[]|,.;:")
    return re.sub(_DASH, " ", _PRIVATE_NOTE_PREFIX.sub("", label).strip(" •*()[]|,.;:"))

CREDENTIAL_KINDS = frozenset({"degree", "certificate", "license", "high_school", "diploma", "generic"})
CREDENTIAL_STATES = frozenset({"earned", "pending", "failed", "not_issued", "incomplete", "unknown"})

def credential_qualification(text: str) -> dict[str, str] | None:
    label = _qualification_label(text)
    match = _EXPLICIT_QUALIFIER.match(label)
    if not match:
        if re.fullmatch(r"(?:unfinished|incomplete|pending|unissued)", label, re.I):
            return {"kind":"generic", "status":"pending" if label.casefold()=="pending" else "not_issued" if label.casefold()=="unissued" else "incomplete"}
        return None
    phrase = match[0]
    if re.search(r"\bhigh school\b", phrase, re.I): kind="high_school"
    elif _CERTIFICATE_WORD.search(phrase): kind="certificate"
    elif _LICENSE_WORD.search(phrase): kind="license"
    elif _DEGREE_WORD.search(phrase) or re.search(r"\bgraduat\w*\b", phrase, re.I): kind="degree"
    elif re.search(r"\bdiploma\b", phrase, re.I): kind="diploma"
    else: kind="generic"
    status = ("pending" if re.search(_STATUS_PENDING,phrase,re.I) else
              "not_issued" if re.search(r"\b(?:unissued|issued|awarded|conferred|granted)\b",phrase,re.I) else
              "failed" if re.search(r"\bpass\b.*\bexam\b",phrase,re.I) else "incomplete")
    return {"kind":kind,"status":status}

def _qualification_kind(text: str) -> str | None:
    value=credential_qualification(text)
    return value["kind"] if value else None

# A11: institutional metadata may itself contain "certification" or
# "licensing". An institution designator is not an award assertion. Explicit
# award wording or a whole mixed statement remains subject to normal custody.
_INSTITUTION = re.compile(r"\b(?:certification|licensing|licensure|credentialing)\s+(?:board|council|commission|authority|agency|association|society|academy|institute|university|college|foundation|department|committee|bureau|office|school)(?:\s+of\b|\s*\.?$)",re.I)
_AWARD_ASSERTION = re.compile(r"\b(?:earned|obtained|awarded|received|hold|holds|certified|licensed|certificate|degree|diploma|credential|licen[cs]e)\b|\bcertification\s+(?:of|in|for|from|by|at)\b|\b(?:bachelor|master|associate)(?:['’]s|\s+(?:degree|of|in))\b|\b(?:high school diploma|ged|doctorate|[mb]\.?\s?(?:[sa]|sc|ba)|a\.?a|a\.s|ph\.?d|jd)\b",re.I)
_INSTITUTION_MODIFIER = re.compile(r"\b(?:certification|licensing|licensure|credentialing)\b",re.I)

# A12: a verified initialism suffix is metadata only; never strip arbitrary
# parentheses or qualification words from an actual award statement.
_INSTITUTION_REVERSED = re.compile(r"\b(?:board|council|commission|authority|agency|association|society|academy|institute|university|college|foundation|department|committee|bureau|office|school)\s+of\s+(?:certification|licensing|licensure|credentialing)\s*\.?$",re.I)

def _issuer_metadata(text: str) -> bool:
    value=text.strip()
    if re.search(r"[,;|\r\n]",value):return False
    acronym=re.fullmatch(r"(.+?)\s+\(([A-Z]{2,12})\)\.?",value)
    if acronym:
        name,initials=acronym.groups()
        words=name.split()
        if not all(re.fullmatch(r"[A-Za-z]+",word) for word in words):return False
        if initials != ''.join(word[0].upper() for word in words):return False
        value=name
    return (bool(_INSTITUTION.search(value) or _INSTITUTION_REVERSED.search(value))
            and len(_INSTITUTION_MODIFIER.findall(value))==1 and not _AWARD_ASSERTION.search(value))


def credential_claim_kinds(text: str) -> set[str]:
    claim=re.sub(_DASH," ",_SUFFIX.sub("",text))
    award=_OCCUPATIONAL_TITLE.sub("",claim)
    # For kind recognition only, exclude independently delimited issuer metadata.
    # The exact award source identity still retains every metadata character.
    award=" ".join(part for part in re.split(r"[,;|\r\n]",award) if not _issuer_metadata(part))
    if not award.strip() or _qualification_kind(claim) is not None or re.match(r"^(?:[•*] )?(?:course\s*work|courses?|studied|studies|classes|attended)\b",claim,re.I):return set()
    # Ordinary work actions mentioning licenses or certification systems are
    # not a personal award claim unless they also assert an earned credential.
    if re.match(r"^(?:[•*] )?(?:analyzed|managed|built|developed|reviewed|coordinated|maintained|processed|tracked|improved|supported|implemented|automated|designed|led|verified|audited|resolved|created|monitored|updated|validated|deployed|documented|configured)\b",award,re.I) and not re.search(r"\b(?:earned|obtained|awarded|hold|received)\b",award,re.I):return set()
    kinds=set()
    if _HIGH_SCHOOL.search(award):kinds.add("high_school")
    elif re.search(r"\bdiploma\b",award,re.I):kinds.add("diploma")
    if re.search(r"\b(?:degree|bachelor(?:['’]s)?|master(?:['’]s| of| in)|associate(?:['’]s| degree| of| in)|doctorate|[mb]\.?\s?(?:[sa]|sc|ba)|a\.?a|a\.s|ph\.?d|jd|ged)\b",award,re.I) or re.search(r"\bAS\b",award):kinds.add("degree")
    if _CERTIFICATE_WORD.search(award):kinds.add("certificate")
    if _LICENSE_WORD.search(award):kinds.add("license")
    if not kinds and re.match(r"^(?:[•*] )?(?:(?:earned|obtained|professional|hold|holds) )?credential\b",award,re.I):kinds.add("generic")
    return kinds

def credential_claim_units(text: str) -> list[str]:
    """A7: separate recognized award claims before identity comparison."""
    parts=[part.strip() for part in re.split(r"[,;|\n]|\s+(?:and|&)\s+",text,flags=re.I) if part.strip()]
    claims=[part for part in parts if credential_claim_kinds(part)]
    return claims or ([text] if credential_claim_kinds(text) else [])

def credential_identity(text: str) -> str:
    import unicodedata
    return " ".join(unicodedata.normalize("NFC",text).strip().removeprefix("•").split()).removesuffix(".").casefold()

_WORK_CLAUSE = re.compile(r"^(?:[•*] )?(?:analyzed|managed|built|developed|reviewed|coordinated|maintained|processed|tracked|improved|supported|implemented|automated|designed|led|verified|audited|resolved|created|monitored|updated|validated|deployed|documented|configured)\s+\S",re.I)

def _credential_source_clauses(text: str) -> list[str]:
    """A10: split only explicit work boundaries; preserve adjacent issuer metadata."""
    def work(value):
        return bool(_WORK_CLAUSE.match(value)) and not credential_claim_kinds(value)
    # A line break or semicolon is a candidate delimiter, not evidence that
    # the adjacent nonwork text is independent. Retain contiguous institution,
    # subject and other award metadata unless a positive work action separates it.
    parts=re.split(r"(\r?\n|[ \t]*;[ \t]*|[ \t]+(?:and|&)[ \t]+)",text,flags=re.I)
    result=[]
    clause=parts[0].strip()
    for delim,part in zip(parts[1::2],parts[2::2]):
        part=part.strip()
        if not part:continue
        if work(part) or (work(clause) and credential_claim_kinds(part)):
            if clause:result.append(clause)
            clause=part
        else:
            clause += delim+part
    if clause:result.append(clause)
    return [part for part in result if credential_claim_kinds(part)] if any(work(part) for part in result) else []

def credential_award_identities(text: str) -> set[str]:
    """A8: canonical source award words, not a broad kind or fuzzy alias."""
    if not isinstance(text,str):return set()
    head=_SUFFIX.sub("",text).strip()
    units=credential_claim_units(head)
    if not units:return set()
    def canonical(value):
        value=re.sub(rf"(?<=[^\W\d_]){_DASH}(?=[^\W\d_])"," ",value)
        return credential_identity(value)
    # Keep issuer and field text on a single award. Only a recognized compound
    # row contributes its separate full award clauses; no guessed equivalents.
    return {canonical(head),*(canonical(unit) for unit in units if len(units)>1),
            *(canonical(clause) for clause in _credential_source_clauses(head))}

def credential_text_supported(text: str, approved: list[str]) -> bool:
    """Exact source award wording or a composition of exact supplied statements."""
    if credential_qualification(text) is not None:return False
    if not credential_claim_units(text):return True
    supplied={credential_identity(line) for item in approved for line in item.splitlines() if line.strip()}
    if credential_identity(text) in supplied:return True
    parts=[credential_identity(part) for part in re.split(r"[,;|]|\s+(?:and|&)\s+",text,flags=re.I) if part.strip()]
    return len(parts)>1 and all(part in supplied for part in parts)

def credential_record(record: dict, statement: str | None = None, *, qualification: bool = False) -> dict:
    if (type(record) is not dict or any(type(k) is not str for k in record) or set(record)!={"kind","status","source_ref"}
        or type(record["kind"]) is not str or record["kind"] not in CREDENTIAL_KINDS or type(record["status"]) is not str or record["status"] not in CREDENTIAL_STATES
        or type(record["source_ref"]) is not str or not record["source_ref"].strip() or len(record["source_ref"])>500
        or any(ord(c)<32 or 0x7f<=ord(c)<=0x9f for c in record["source_ref"])):
        raise ValueError("Invalid private credential evidence record")
    if qualification:
        if record["status"]=="earned":raise ValueError("Qualification must describe an unresolved award state")
    elif statement is None or (len(credential_claim_units(statement))!=1 or credential_claim_kinds(credential_claim_units(statement)[0])!={record["kind"]}):
        raise ValueError("Credential record does not identify one matching award claim")
    return dict(record)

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
    suffix = _SUFFIX.search(line)
    if suffix and re.fullmatch(r"(?:pending|unissued)",_qualification_label(re.sub(_DASH," ",suffix[0])).strip(),re.I):return ""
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
    kind = _qualification_kind(following)
    note = _qualification_label(following)
    claims = credential_claim_kinds(previous)
    if kind is None or not claims:return False
    if kind == "generic":return True
    if kind == "degree" and "high_school" in claims and not _COLLEGE_CONTEXT.search(note):return True
    if kind == "diploma" and "high_school" in claims and not _COLLEGE_CONTEXT.search(note):return True
    return kind in claims


def credential_holds(items: list[str], *, qualifies: dict[int, int] | None = None,
                     credentials: dict[int, dict] | None = None,
                     qualification_records: dict[int, dict] | None = None) -> set[int]:
    """Resolve private award states before selecting or rendering evidence."""
    links = qualifies if qualifies is not None else {}
    records=credentials if credentials is not None else {}
    notes=qualification_records if qualification_records is not None else {}
    for mapping in (links,records,notes):
        if type(mapping) is not dict or any(type(i) is not int or not 0<=i<len(items) or not isinstance(items[i],str) for i in mapping):raise ValueError("Invalid credential evidence relationship")
    if set(records)&set(notes):raise ValueError("Credential and qualification records must be separate")
    claims={i:credential_record(v,items[i]) for i,v in records.items()}
    typed_notes={i:credential_record(v,qualification=True) for i,v in notes.items()}
    if not set(typed_notes)<=set(links):raise ValueError("Private qualification requires an exact award relationship")
    for note,award in links.items():
        if type(award) is not int or not 0<=award<len(items) or note==award or not isinstance(items[award],str):raise ValueError("Invalid credential qualification relationship")
        if note in typed_notes:
            kinds=credential_claim_kinds(items[award]);kind=typed_notes[note]["kind"]
            if not kinds or (kind!="generic" and kind not in kinds):raise ValueError("Invalid credential qualification relationship")
        elif not withheld_credential(items[award],items[note]):raise ValueError("Invalid credential qualification relationship")
    held=set(links.values())|set(links)|{i for i,v in claims.items() if v["status"]!="earned"}
    seen_notes: set[str] = set()
    for index, note in enumerate(items):
        if index in links or not isinstance(note, str):
            continue
        label = _qualification_label(note)
        if _qualification_kind(label) is None:
            continue
        held.add(index)
        if label in seen_notes:continue
        seen_notes.add(label)
        candidates = [i for i in range(len(items)) if i != index and isinstance(items[i], str)
                      and i not in held and withheld_credential(items[i], note)]
        # Do not guess which of several same-kind awards the caveat refers to.
        held.update(candidates)
    # A8: private uncertainty belongs to the exact award, not just the
    # row ID. A duplicate import (including a separate earned assertion)
    # cannot override it. Reconcile the original source records explicitly.
    for i,item in enumerate(items):
        if isinstance(item,str) and _SUFFIX.search(item) and credential_award_identities(item):
            held.add(i)
    blocked={key for i in held for key in credential_award_identities(items[i])}
    held.update(i for i,item in enumerate(items) if credential_award_identities(item)&blocked)
    return held


def candidate_prose(text: str, *, exact: tuple[str, ...] = ()) -> str:
    """Render narrative fields. Skip empty results and keep all originals for review.

    Supply exact names, identifiers or quotations from the source in exact.
    Never apply this to structured disclosures, form answers or markup.
    """
    terms = {v for v in exact if isinstance(v, str) and v and "\n" not in v and "\r" not in v and re.search(_DASH, v)}
    patterns = [r"\ue000"]
    for term in sorted(terms, key=lambda v: (-len(v), v)):
        patterns.append(rf"(?<!\w)(?<!{_DASH}){re.escape(term)}(?!\w)(?!{_DASH})")
    patterns.append(_LITERAL)
    values: list[str] = []

    def hold(match: re.Match[str]) -> str:
        values.append(match[0])
        kind = "d" if re.fullmatch(_DATE, match[0]) else "v"
        return f"\ue000{kind}{len(values) - 1}\ue001"

    # Reserve the marker itself so user text can never address another literal.
    masked = re.sub("|".join(patterns), hold, text).replace("\u00ad", "")
    output: list[str] = []
    private = False
    parts = masked.splitlines(keepends=True)
    restore = lambda value: re.sub(r"\ue000[dv](\d+)\ue001", lambda m: values[int(m[1])], value)
    held = credential_holds([restore(part.rstrip("\r\n")) for part in parts])
    for index, part in enumerate(parts):
        raw = part.rstrip("\r\n")
        check = " ".join(raw.split())
        if re.match(r"^(?:[•*] )?(?:(?:private|internal|reviewer|editorial|review) (?:notes?|review)|gap analysis)\s*(?::|$)", check, re.I):
            private = True
        if private:
            if not check:
                private = False
            continue
        if index in held or _qualification_kind(restore(check)) is not None:
            continue
        clean = _line(raw) if raw.strip() else raw
        if clean or not raw.strip():
            output.append(clean + part[len(raw):])
    return re.sub(r"\ue000[dv](\d+)\ue001", lambda m: values[int(m[1])], "".join(output))
