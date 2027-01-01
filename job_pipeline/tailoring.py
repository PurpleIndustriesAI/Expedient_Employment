"""Evidence-bound resume-tailoring guidance that never rewrites source facts."""

from __future__ import annotations

from typing import Any

from .candidate_prose import candidate_prose, credential_holds, credential_claim_units, credential_text_supported
from .jobs import Job
from .matching import MatchResult
from .util import normalize_term, normalize_space, unique_preserving_order


DOCUMENT_INSTRUCTIONS = (
    "For resumes, cover letters, application narratives and employer messages, "
    "lead with specific achievements supported by the candidate's evidence. "
    "Describe coursework by subject. Keep work locations under experience. "
    "Treat credential award status and source evidence separately; only a supported earned award may appear. "
    "Keep pending, failed, unissued or uncertain award states in private source review. "
    "Keep private doubts, missing qualifications, editorial notes and defensive labels "
    "out of employer copy. Preserve factual limits, estimates, exact names, identifiers "
    "and contact details. Use short sentences, real bullets, and the word to for ranges. "
    "Rephrase compounds naturally. Use no hyphens or dash characters in authored prose. "
    "Return each employer document as plain text inside <candidate_document> and "
    "</candidate_document>. Keep commentary outside those tags. "
    "Leave source records, required form answers and private reviews separate and accurate."
)


def candidate_bullets(evidence: list[str], *, exact: tuple[str, ...] = (), qualifies: dict[int, int] | None = None, credentials: dict[int, dict] | None = None, qualification_records: dict[int, dict] | None = None) -> list[str]:
    """Build copy only from candidate evidence. Never promote an ATS suggestion or gap."""
    held = credential_holds(evidence, qualifies=qualifies, credentials=credentials, qualification_records=qualification_records)
    lines = (
        line.strip().removeprefix("•").strip()
        for index, item in enumerate(evidence) if isinstance(item, str)
        if index not in held
        for line in candidate_prose(item, exact=exact).splitlines()
    )
    return unique_preserving_order(lines)[:5]


def _is_documented(keyword: str, match: MatchResult) -> bool:
    if not candidate_prose(keyword):return False
    if credential_claim_units(keyword):
        return credential_text_supported(keyword, match.matched_evidence)
    needle = normalize_term(keyword)
    if not needle:
        return False
    evidence = normalize_term(
        " ".join([*match.matched_skills, *match.matched_evidence])
    )
    return needle in evidence or any(
        needle in normalize_term(skill) or normalize_term(skill) in needle
        for skill in match.matched_skills
    )


def build_tailoring_plan(
    job: Job,
    match: MatchResult,
    resume_matcher: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return structured, truthful tailoring guidance for human review."""
    external = resume_matcher or {}
    suggested = [
        normalize_space(str(value))
        for value in external.get("injectable_keywords", [])
        if normalize_space(str(value))
    ]
    missing = [
        normalize_space(str(value))
        for value in external.get("missing_keywords", [])
        if normalize_space(str(value))
    ]
    supported_suggestions = [value for value in suggested if _is_documented(value, match)]
    unsupported = [
        value
        for value in unique_preserving_order([*suggested, *missing])
        if not _is_documented(value, match)
    ]
    priority_keywords = unique_preserving_order(
        [*(term for term in match.matched_skills[:10] if not credential_claim_units(term) or _is_documented(term,match)), *supported_suggestions]
    )
    recommendations = [
        normalize_space(str(value))
        for value in external.get("recommendations", [])
        if normalize_space(str(value))
    ]
    bullets = candidate_bullets(match.matched_evidence)
    return {
        "schema_version": 1,
        "target_title": job.title,
        "summary_focus": bullets[:2],
        "priority_keywords_supported_by_resume": priority_keywords,
        "evidence_bullets": bullets,
        "gaps_to_address_truthfully": match.gaps[:8],
        "external_recommendations_for_review": recommendations[:8],
        "do_not_add_without_resume_evidence": unsupported[:12],
        "source_resume_must_remain_unchanged": True,
        "auto_edit_performed": False,
        "required_human_review": True,
    }
