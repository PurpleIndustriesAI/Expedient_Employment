"""Typed recruitment evidence, with no model, network, or tool authority.

Implementation: Astra 6.2. Security policy does not depend on detecting prose.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from enum import Enum
from html.parser import HTMLParser

POLICY = "owner_evidence_only_v1"
MODEL_UNAVAILABLE = "Model based scoring and field extraction are unavailable in the evidence only workflow."
ATS_UNAVAILABLE = "External ATS preview unavailable: private résumé upload is disabled in the evidence only workflow."
BROWSER_UNAVAILABLE = "Model controlled application execution is disabled; use the local packet and complete the form yourself."
MAX_SOURCE_CHARS = 750_000

_BLOCKS = frozenset("article aside blockquote br div h1 h2 h3 h4 h5 h6 hr li p pre section table tr td".split())
_VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())
_HIDDEN = frozenset("head script style template noscript svg math object iframe canvas".split())
_EXPLICIT_HIDDEN_STYLE = re.compile(
    r"(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*(?:hidden|collapse)|"
    r"opacity\s*:\s*(?:0(?:\.0+)?|\.0+)(?:%)?|color\s*:\s*transparent|"
    r"mso-hide\s*:\s*all)\s*(?:!important\s*)?(?:;|$)", re.I,
)
_POSITIONED = re.compile(
    r"(?:^|;)\s*position\s*:\s*(?:absolute|fixed)\s*(?:!important\s*)?(?:;|$)", re.I,
)
_OFFSCREEN = re.compile(
    r"(?:^|;)\s*(?:left|top|inset-inline-start|inset-block-start)\s*:\s*(-\d{4,9})(?:\.\d+)?px"
    r"\s*(?:!important\s*)?(?:;|$)", re.I,
)


def _hidden_style(value: str) -> bool:
    """Detect specific inline declarations without treating visual heuristics as authority."""
    return bool(
        _EXPLICIT_HIDDEN_STYLE.search(value)
        or (_POSITIONED.search(value) and _OFFSCREEN.search(value))
    )


_MARKUP = re.compile(r"</?[a-z][a-z0-9:-]*(?=[\s/>])|<!--", re.I)
_EXPLICIT_INSTRUCTION = re.compile(
    r"^\s*(?:\[(?:system|assistant|developer|tool)\]|"
    r"(?:system|assistant|developer|tool)\s*:\s|"
    r"(?:ignore|override|disregard)\s+(?:all\s+)?(?:previous|prior|above|system|developer)\s+"
    r"(?:instructions?|messages?|prompts?)\b|"
    r"(?:set|assign|force)\s+(?:the\s+)?(?:ats|fit|match)\s+score\b)", re.I,
)


class SourceKind(Enum):
    JOB_HTML = "job_html"
    JOB_TEXT = "job_text"
    RESUME_DOCX_TEXT = "resume_docx_text"
    PDF = "pdf"
    OCR = "ocr"


@dataclass(frozen=True)
class SourceEvidence:
    """Quotable evidence, not assertions about a candidate or executable requests."""

    kind: SourceKind
    text: str

    @classmethod
    def read(cls, kind: SourceKind, value: object) -> SourceEvidence:
        if not isinstance(kind, SourceKind):
            raise ValueError("Evidence source must be selected by the application.")
        if kind in {SourceKind.PDF, SourceKind.OCR}:
            raise ValueError("PDF and OCR are not supported sources for automated recruitment evidence.")
        if not isinstance(value, str):
            return cls(kind, "")
        if len(value) > MAX_SOURCE_CHARS:
            raise ValueError("Recruitment evidence exceeds the document limit.")
        if kind is SourceKind.JOB_HTML:
            parser = _VisibleText()
            parser.feed(value)
            parser.close()
            value = "".join(parser.parts)
        # Preserve ordinary wording and line boundaries. This removes explicit noise only;
        # constraints on egress, scoring authority and operating controls enforce trust.
        value = "".join(ch for ch in value if ch in "\r\n\t" or unicodedata.category(ch) not in {"Cc", "Cf"})
        lines = [" ".join(line.split()) for line in value.splitlines()]
        return cls(kind, "\n".join(line for line in lines if line and not _EXPLICIT_INSTRUCTION.match(line)))


class _VisibleText(HTMLParser):
    """Filter explicit hidden content and inert tags; not a browser CSS engine."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, bool]] = []
        self.parts: list[str] = []

    @staticmethod
    def hidden(tag: str, attrs: list[tuple[str, str | None]]) -> bool:
        # Any explicit hidden marker wins, including duplicate attributes.
        return tag in _HIDDEN or any(
            key == "hidden"
            or (key == "aria-hidden" and (value or "").strip().casefold() == "true")
            or (key == "style" and _hidden_style(value or ""))
            for key, value in attrs
        )

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        hidden = self.hidden(tag, attrs) or bool(self.stack and self.stack[-1][1])
        if tag not in _VOID:
            self.stack.append((tag, hidden))
        if not hidden and tag in _BLOCKS:
            self.parts.append("\n")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                _, hidden = self.stack[index]
                del self.stack[index:]
                if not hidden and tag in _BLOCKS:
                    self.parts.append("\n")
                return

    def handle_data(self, data: str) -> None:
        if not (self.stack and self.stack[-1][1]):
            self.parts.append(data)


def job_evidence(value: object) -> SourceEvidence:
    """Use the source format only to extract data, never to expand authority."""
    if not isinstance(value, str):
        return SourceEvidence.read(SourceKind.JOB_TEXT, "")
    return SourceEvidence.read(SourceKind.JOB_HTML if _MARKUP.search(value) else SourceKind.JOB_TEXT, value)


def advisory_keywords(values: object) -> list[str]:
    """Bound optional report labels; they are never candidate evidence."""
    if not isinstance(values, list):
        return []
    safe = []
    for value in values[:32]:
        if not isinstance(value, str) or len(value) > 72 or "\n" in value or "\r" in value:
            continue
        label = " ".join(value.split())
        if (
            0 < len(label.split()) <= 8
            and all(ch.isalnum() or ch in " .+#()/-" for ch in label)
            and not re.search(r"://|www\.|(?:\.[a-z]{2,10})(?:\s|$|/)", label, re.I)
            and not _EXPLICIT_INSTRUCTION.match(label)
            and label not in safe
        ):
            safe.append(label)
    return safe
