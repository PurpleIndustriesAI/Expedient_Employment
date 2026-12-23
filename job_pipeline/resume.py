"""Read supported DOCX text for an inert preview, not as approved evidence."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from .evidence_boundary import SourceEvidence, SourceKind
from .util import normalize_space, unique_preserving_order


WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_DOCX_BYTES = 20 * 1024 * 1024
MAX_WORD_XML_BYTES = 2 * 1024 * 1024
_EXCLUDED_WORD_TREE = frozenset(f"{WORD_NS}{tag}" for tag in (
    "del", "moveFrom", "drawing", "pict", "object", "txbxContent", "instrText", "fldSimple",
    "commentRangeStart", "commentRangeEnd", "commentReference", "rPr", "pPr",
))


def _run_hidden(node: ElementTree.Element) -> bool:
    if node.tag != f"{WORD_NS}r":
        return False
    properties = node.find(f"{WORD_NS}rPr")
    if properties is None:
        return False
    for key in ("vanish", "specVanish", "webHidden"):
        for flag in properties.findall(f"{WORD_NS}{key}"):
            if flag.get(f"{WORD_NS}val", "true").casefold() not in {"0", "false", "off"}:
                return True
    return False



class ResumeError(RuntimeError):
    """Raised when the corrected DOCX resume cannot be read safely."""


def extract_docx_text(path: Path) -> str:
    """Extract paragraphs and table-cell text from DOCX in document order."""
    if not path.exists():
        raise ResumeError("Selected resume not found.")
    if path.suffix.casefold() != ".docx":
        raise ResumeError("The resume must be a .docx file.")

    try:
        if path.stat().st_size > MAX_DOCX_BYTES:
            raise ResumeError("DOCX exceeds the archive limit.")
        with zipfile.ZipFile(path) as archive:
            members = [entry for entry in archive.infolist() if entry.filename == "word/document.xml"]
            if len(members) != 1 or members[0].file_size > MAX_WORD_XML_BYTES:
                raise ResumeError("DOCX document XML is missing, ambiguous or exceeds the limit.")
            with archive.open(members[0]) as document:
                xml = document.read(MAX_WORD_XML_BYTES + 1)
            if len(xml) > MAX_WORD_XML_BYTES:
                raise ResumeError("DOCX document XML exceeds the limit.")
    except (zipfile.BadZipFile, KeyError, OSError, RuntimeError) as exc:
        if isinstance(exc, ResumeError):
            raise
        raise ResumeError("Selected DOCX could not be read.") from None

    try:
        markup = xml.decode("utf-8-sig")
    except UnicodeError:
        raise ResumeError("DOCX document XML must use UTF 8.") from None
    if "\x00" in markup or "<!DOCTYPE" in markup.upper() or "<!ENTITY" in markup.upper():
        raise ResumeError("Word document XML declarations are not allowed.")

    try:
        # DTD and entity declarations are rejected before the parser sees the bytes.
        root = ElementTree.fromstring(markup)  # nosec B314
    except (ElementTree.ParseError, ValueError):
        raise ResumeError("Invalid Word document XML.") from None

    body = root.find(f"{WORD_NS}body")
    if root.tag != f"{WORD_NS}document" or body is None:
        raise ResumeError("Selected DOCX does not contain a Word document body.")

    def readable(start: ElementTree.Element):
        pending = [start]
        while pending:
            node = pending.pop()
            if node.tag in _EXCLUDED_WORD_TREE or _run_hidden(node):
                continue
            yield node
            pending.extend(reversed(list(node)))

    lines: list[str] = []
    for paragraph in readable(body):
        if paragraph.tag != f"{WORD_NS}p":
            continue
        fragments: list[str] = []
        for node in readable(paragraph):
            if node.tag == f"{WORD_NS}t" and node.text:
                fragments.append(node.text)
            elif node.tag == f"{WORD_NS}tab":
                fragments.append("\t")
            elif node.tag in {f"{WORD_NS}br", f"{WORD_NS}cr"}:
                fragments.append("\n")
        for fragment in "".join(fragments).splitlines():
            line = normalize_space(fragment)
            if line and (not lines or line != lines[-1]):
                lines.append(line)
    try:
        return SourceEvidence.read(SourceKind.RESUME_DOCX_TEXT, "\n".join(lines)).text
    except ValueError as exc:
        raise ResumeError(str(exc)) from None


def redact_contact_details(text: str) -> str:
    """Replace email, North American phone, and LinkedIn URL patterns with labels."""
    text = re.sub(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", "[EMAIL REDACTED]", text)
    text = re.sub(
        r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}(?!\d)",
        "[PHONE REDACTED]",
        text,
    )
    text = re.sub(r"(?i)https?://(?:www\.)?linkedin\.com/\S+", "[LINKEDIN REDACTED]", text)
    return text


def resume_context(path: Path | None) -> str:
    """Return redacted text for an inert preview, or empty if omitted."""
    if not path:
        return ""
    return redact_contact_details(extract_docx_text(path))


def resume_terms(text: str) -> list[str]:
    """Extract conservative, job-relevant terms; never return contact data."""
    catalog = [
        "Greenhouse ATS",
        "Ashby ATS",
        "G Suite",
        "Microsoft Excel",
        "ChatGPT",
        "Gemini",
        "Claude",
        "recruiting coordination",
        "candidate experience",
        "interview scheduling",
        "onboarding",
        "project management",
        "sales operations",
        "technical recruiting",
        "data analysis",
        "database management",
        "cross-functional collaboration",
        "knowledge management",
        "LLM",
    ]
    aliases = {
        "Ashby ATS": ("ashby ats", "ashby"),
    }
    normalized = text.casefold()
    found = [
        term
        for term in catalog
        if any(re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", normalized)
               for alias in aliases.get(term, (term.casefold(),)))
    ]
    return unique_preserving_order(found)
