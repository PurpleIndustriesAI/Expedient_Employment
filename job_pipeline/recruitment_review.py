"""Owner selected recruitment operations. Implementation: Astra 6.2."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
import zipfile
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Mapping

from .agents import ApplicationDraft
from .evidence_boundary import job_evidence
from .jobs import Job
from .matching import _skill_matches, score_job
from .resume import MAX_DOCX_BYTES
from .storage import JobStore
from .util import normalize_term

_JOB_ID = re.compile(r"[A-Za-z0-9_-]{8,80}")
_SHA256 = re.compile(r"[a-f0-9]{64}")


def validated_job_id(value: object) -> str:
    if not isinstance(value, str) or _JOB_ID.fullmatch(value) is None:
        raise ValueError("Select a stored role.")
    return value


def fingerprint(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def role_fingerprint(job: Job) -> str:
    """Bind the approved selection to the stored posting and its scored fields."""
    record = job.to_dict()
    record.pop("raw", None)
    return fingerprint(record)


def selected_resume(path: Path) -> tuple[Path, str]:
    """Read only the explicit local selection for size and integrity checks."""
    if not path.is_absolute() or path.suffix.casefold() != ".docx" or path.is_symlink():
        raise ValueError("Select a local DOCX résumé.")
    try:
        # Avoid opening network share paths and named pipes. The native picker
        # supplies the path; it is never accepted from a renderer or model.
        normalized = str(path).replace("\\", "/")
        if normalized.startswith("//"):
            raise ValueError("Select a local DOCX résumé, not a network share.")
        resolved = path.resolve(strict=True)
        if str(resolved).replace("\\", "/").startswith("//"):
            raise ValueError("Select a local DOCX résumé, not a network share.")
        if not resolved.is_file() or resolved.stat().st_size > MAX_DOCX_BYTES:
            raise ValueError("Select a local DOCX résumé no larger than 20 MiB.")
        if not zipfile.is_zipfile(resolved):
            raise ValueError("The selected file is not a DOCX document.")
        with zipfile.ZipFile(resolved) as archive:
            parts = [item for item in archive.infolist() if item.filename == "word/document.xml"]
            if len(parts) != 1:
                raise ValueError("The selected DOCX document is invalid.")
        digest = hashlib.sha256()
        with resolved.open("rb") as file:
            remaining = MAX_DOCX_BYTES + 1
            while chunk := file.read(min(65536, remaining)):
                remaining -= len(chunk)
                if remaining <= 0:
                    raise ValueError("Selected résumé exceeds 20 MiB.")
                digest.update(chunk)
        return resolved, digest.hexdigest()
    except (OSError, zipfile.BadZipFile):
        raise ValueError("The selected résumé is unavailable.") from None


def _role_label(value: str) -> str:
    return " ".join(job_evidence(value).text.split())[:180]


class OwnerRecruitmentReview:
    """Private app controls, not assistant, scheduler, or workflow tools."""

    def __init__(self, root: Path):
        self.root = root
        self.database = root / "data" / "jobs.sqlite3"
        self._prepare_lock = threading.Lock()

    def _connect(self) -> sqlite3.Connection:
        if not self.database.is_file():
            raise ValueError("No stored roles yet. Import or find a public posting first.")
        connection = sqlite3.connect(self.database.resolve().as_uri() + "?mode=ro", uri=True)
        connection.row_factory = sqlite3.Row
        return connection

    def roles(self) -> list[dict[str, str]]:
        if not self.database.is_file():
            return []
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT id, title, company FROM jobs ORDER BY updated_at DESC, id LIMIT 200"
            ).fetchall()
        return [{"id": row["id"], "title": _role_label(row["title"]), "company": _role_label(row["company"])}
                for row in rows if isinstance(row["id"], str) and _JOB_ID.fullmatch(row["id"])]

    def _role(self, job_id: object) -> Job:
        identifier = validated_job_id(job_id)
        with closing(self._connect()) as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (identifier,)).fetchone()
        if not row:
            raise ValueError("This role is no longer available. Refresh the list.")
        return JobStore._job_from_row(row)

    def coverage(self, job_id: object) -> dict[str, Any]:
        from .cli import load_profile

        job = self._role(job_id)
        result: dict[str, Any] = {
            "id": job.id, "title": _role_label(job.title), "company": _role_label(job.company),
            "role_fingerprint": role_fingerprint(job), "available": False,
            "matched_skills": [], "stated_matched": [], "stated_missing": [], "stated_total": None,
            "skills_score": None, "fit_score": None,
        }
        if not (self.root / "config" / "profile.json").is_file():
            return result
        profile = load_profile(self.root)
        approved = profile["candidate"].get("skills", [])
        if profile.get("source", {}).get("profile_kind") == "blank_template" and not approved:
            return result
        match = score_job(job, profile)
        stated: dict[str, str] = {}
        for label in job.required_skills[:40]:
            text = _role_label(label)
            normalized = normalize_term(text)
            if normalized:
                stated.setdefault(normalized, text)
        covered = [value for value in stated.values() if _skill_matches(approved, value)]
        result.update({
            "available": True, "fit_score": match.deterministic_score,
            "skills_score": match.components["skills"], "matched_skills": match.matched_skills,
            "stated_matched": covered, "stated_missing": [value for value in stated.values() if value not in covered],
            "stated_total": len(stated) if stated else None,
        })
        return result

    def prepare(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        from .cli import prepare_selected_application

        if set(payload) != {"job_id", "role_fingerprint", "resume_path", "resume_sha256"}:
            raise ValueError("Unexpected draft request fields.")
        job_id = validated_job_id(payload["job_id"])
        digest, path, expected_resume = payload["role_fingerprint"], payload["resume_path"], payload["resume_sha256"]
        if (not isinstance(digest, str) or _SHA256.fullmatch(digest) is None
                or not isinstance(expected_resume, str) or _SHA256.fullmatch(expected_resume) is None
                or not isinstance(path, str)):
            raise ValueError("Select a role and résumé again.")
        if not self._prepare_lock.acquire(blocking=False):
            raise ValueError("Another draft is being prepared. Wait and check its result.")
        try:
            if role_fingerprint(self._role(job_id)) != digest:
                raise ValueError("The stored role changed. Review the new version before preparing a draft.")
            resume = Path(path)
            args = SimpleNamespace(
                job_id=job_id, database=self.database, agent_b_review=None, handoff_max_age_hours=24,
                application_profile=self.root / "data" / "application_profile.json", resume=resume,
            )
            draft: ApplicationDraft = prepare_selected_application(
                args, self.root, expected_role=digest, expected_resume=expected_resume
            )
        except FileNotFoundError:
            raise ValueError("A current Agent B review and consented application profile are required.") from None
        finally:
            self._prepare_lock.release()
        return {"status": draft.status, "unresolved_count": len(draft.unresolved_questions),
                "submitted": False}
