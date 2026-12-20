"""Evidence-bound resume-tailoring guidance that never rewrites source facts."""

from __future__ import annotations

from typing import Any

from .jobs import Job
from .matching import MatchResult
from .util import normalize_term, normalize_space, unique_preserving_order


def _is_documented(keyword: str, match: MatchResult) -> bool:
    needle = normalize_term(keyword)
    if not needle:
        return False
    # A confirmed skill may support its own label, but not arbitrary extra
    # seniority, credentials, industries, or clients appended by a matcher.
    return any(needle == normalize_term(skill) for skill in match.matched_skills)


def _portfolio_focus(title: str) -> str | None:
    """Select optional review guidance from the job title, not from personal claims."""
    words = " " + normalize_term(title) + " "
    families = (
        ("motion", ("motion designer", "motion graphic designer", "motion graphics artist", "motion graphics designer")),
        ("illustration", ("illustrator", "illustration artist")),
        ("graphic design", ("graphic artist", "graphics artist", "production artist", "graphic designer",
                            "graphic design", "brand designer", "visual designer")),
    )
    return next((label for label, variants in families
                 if any(" " + name + " " in words for name in variants)), None)


def _portfolio_review(title: str) -> dict[str, Any] | None:
    focus = _portfolio_focus(title)
    if not focus:
        return None
    checkpoint = {
        "motion": "Describe pacing and motion choices; note the approved clip and your exact contribution.",
        "illustration": "Show one permitted process study and explain the illustration choices you made.",
        "graphic design": "Explain the design brief, visual hierarchy, and final production format.",
    }[focus]
    return {
        "role_family": focus,
        "status": "guidance_only",
        "ats_document": "Keep the resume selectable as plain text with conventional headings.",
        "companion": "Select one to three existing approved work samples relevant to this posting.",
        "review": [checkpoint, "Distinguish individual work from team contributions.",
                   "Verify tools, outcomes, client attribution, and permission to share each asset."],
        "samples_selected": [],
        "auto_attach": False,
    }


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
        [*match.matched_skills[:10], *supported_suggestions]
    )
    recommendations = [
        normalize_space(str(value))
        for value in external.get("recommendations", [])
        if normalize_space(str(value))
    ]
    return {
        "schema_version": 1,
        "target_title": job.title,
        "summary_focus": [
            f"Lead with documented experience most relevant to {job.title}.",
            *match.matched_evidence[:2],
        ],
        "priority_keywords_supported_by_resume": priority_keywords,
        "evidence_bullets": match.matched_evidence[:5],
        "gaps_to_address_truthfully": match.gaps[:8],
        "external_recommendations_for_review": recommendations[:8],
        "do_not_add_without_resume_evidence": unsupported[:12],
        "optional_portfolio_review": _portfolio_review(job.title),
        "source_resume_must_remain_unchanged": True,
        "auto_edit_performed": False,
        "required_human_review": True,
    }
