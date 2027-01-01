"""Original metadata-only resume lineage tools.
Author: OpenAI assistant, exact served model unavailable.
No file access, document parsing, authorization, persistence or network.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

MAX_DOCUMENT = 16 * 1024 * 1024
MAX_MANIFEST = 1024 * 1024
MAX_VERSIONS = 256
DIGEST = re.compile(r"[0-9a-f]{64}\Z", re.ASCII)
FORMATS = frozenset({"pdf", "doc", "docx", "html", "link", "form", "markdown", "json"})
SOURCE_FORMATS = frozenset({"yaml", "json"})
KEYS = frozenset({"schema", "revision", "job_ref", "profile_ref", "format",
                  "artifact_sha256", "preview_sha256", "source_sha256", "design_sha256",
                  "source_format", "renderer_ref", "parent_ref",
                  "restore_ref", "version_ref"})


class VersionError(ValueError):
    """Invalid or stale document binding. Messages contain no document content."""


def _require(ok: bool, reason: str) -> None:
    if not ok:
        raise VersionError(reason)


def _digest(value: Any) -> str:
    _require(type(value) is str and DIGEST.fullmatch(value) is not None, "invalid reference")
    return value


def _bytes_digest(value: bytes) -> str:
    _require(type(value) is bytes and 0 < len(value) <= MAX_DOCUMENT, "invalid document bytes")
    return hashlib.sha256(value).hexdigest()


def _json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def _identity(record: dict[str, Any]) -> str:
    return hashlib.sha256(_json({key: record[key] for key in KEYS if key != "version_ref"})).hexdigest()


def validate_chain(chain: list[dict[str, Any]], *, expected_job_ref: str | None = None) -> list[dict[str, Any]]:
    """Return a detached validated chain; metadata integrity is not authority."""
    _require(type(chain) is list and len(chain) <= MAX_VERSIONS, "invalid chain")
    if expected_job_ref is not None:
        _digest(expected_job_ref)
    out: list[dict[str, Any]] = []
    prior: dict[str, dict[str, Any]] = {}
    for pos, row in enumerate(chain, 1):
        # A3 correction: reject object or str-subclass keys before hashing or equality.
        _require(type(row) is dict and all(type(key) is str for key in row)
                 and set(row) == KEYS, "invalid version fields")
        _require(type(row["schema"]) is int and row["schema"] == 1 and
                 type(row["revision"]) is int and row["revision"] == pos, "invalid revision")
        for key in ("job_ref", "profile_ref", "artifact_sha256", "preview_sha256", "source_sha256",
                    "design_sha256", "renderer_ref", "version_ref"):
            _digest(row[key])
        _require(type(row["format"]) is str and row["format"] in FORMATS, "invalid format")
        _require(type(row["source_format"]) is str and row["source_format"] in SOURCE_FORMATS, "invalid source format")
        if row["parent_ref"] is not None:
            _digest(row["parent_ref"])
        _require(row["parent_ref"] == (out[-1]["version_ref"] if out else None), "invalid parent")
        if out:
            _require(row["job_ref"] == out[0]["job_ref"], "different target job")
        if expected_job_ref is not None:
            _require(row["job_ref"] == expected_job_ref, "different target job")
        if row["restore_ref"] is not None:
            source = prior.get(_digest(row["restore_ref"]))
            _require(source is not None, "unknown restore source")
            _require(all(row[k] == source[k] for k in ("job_ref", "profile_ref", "format",
                         "artifact_sha256", "preview_sha256", "source_sha256", "design_sha256",
                         "source_format", "renderer_ref")), "restore content mismatch")
        _require(row["version_ref"] == _identity(row) and row["version_ref"] not in prior,
                 "version integrity mismatch")
        copy = dict(row)
        out.append(copy)
        prior[copy["version_ref"]] = copy
    return out


def append_version(chain: list[dict[str, Any]], *, expected_tip: str | None,
                   job_ref: str, profile_ref: str, artifact: bytes, preview: bytes,
                   format: str, source: bytes, design: bytes, source_format: str,
                   renderer_ref: str, restore_ref: str | None = None) -> list[dict[str, Any]]:
    """Append only to the supplied expected head; retained bytes stay with caller."""
    _digest(job_ref); _digest(profile_ref); _digest(renderer_ref)
    if expected_tip is not None:
        _digest(expected_tip)
    if restore_ref is not None:
        _digest(restore_ref)
    out = validate_chain(chain, expected_job_ref=job_ref)
    _require(expected_tip == (out[-1]["version_ref"] if out else None), "stale version head")
    _require(len(out) < MAX_VERSIONS, "version limit reached")
    _require(type(format) is str and format in FORMATS, "invalid format")
    _require(type(source_format) is str and source_format in SOURCE_FORMATS, "invalid source format")
    row = {"schema": 1, "revision": len(out) + 1, "job_ref": job_ref,
           "profile_ref": profile_ref, "format": format, "artifact_sha256": _bytes_digest(artifact),
           "preview_sha256": _bytes_digest(preview), "source_sha256": _bytes_digest(source),
           "design_sha256": _bytes_digest(design), "source_format": source_format,
           "renderer_ref": renderer_ref, "parent_ref": expected_tip,
           "restore_ref": restore_ref}
    row["version_ref"] = _identity({**row, "version_ref": ""})
    return validate_chain(out + [row], expected_job_ref=job_ref)


def export_manifest(chain: list[dict[str, Any]]) -> bytes:
    """Private metadata only. Never publish even these digests or opaque refs."""
    payload = _json({"schema": 1, "versions": validate_chain(chain)})
    _require(len(payload) <= MAX_MANIFEST, "manifest too large")
    return payload


def import_manifest(payload: bytes, *, expected_job_ref: str) -> list[dict[str, Any]]:
    """Validate imported metadata; not a restore, approval or authority."""
    _digest(expected_job_ref)
    _require(type(payload) is bytes and 0 < len(payload) <= MAX_MANIFEST, "invalid manifest bytes")
    def unique_pairs(pairs):
        result = {}
        for k, v in pairs:
            _require(type(k) is str, "invalid manifest field")
            _require(k not in result, "duplicate manifest field")
            result[k] = v
        return result
    def bad_constant(_):
        raise VersionError("invalid manifest number")
    try:
        envelope = json.loads(payload.decode("utf8"), object_pairs_hook=unique_pairs,
                              parse_constant=bad_constant)
    except VersionError:
        raise
    except (UnicodeError, ValueError, RecursionError):
        raise VersionError("invalid manifest data") from None
    _require(type(envelope) is dict and all(type(key) is str for key in envelope) and
             set(envelope) == {"schema", "versions"} and
             type(envelope["schema"]) is int and envelope["schema"] == 1, "invalid manifest schema")
    return validate_chain(envelope["versions"], expected_job_ref=expected_job_ref)


def review_binding(chain: list[dict[str, Any]], *, expected_tip: str,
                   job_ref: str, current_profile_ref: str, artifact: bytes,
                   preview: bytes, format: str, source: bytes, design: bytes,
                   source_format: str, renderer_ref: str) -> dict[str, Any]:
    """Check the exact currently displayed version; never grant send authority."""
    # A2 correction: require an explicit canonical target at this exact review boundary.
    _digest(job_ref); _digest(expected_tip); _digest(current_profile_ref); _digest(renderer_ref)
    out = validate_chain(chain, expected_job_ref=job_ref)
    _require(bool(out) and out[-1]["version_ref"] == expected_tip, "stale version head")
    tip = out[-1]
    _require(tip["profile_ref"] == current_profile_ref, "stale profile")
    _require(type(source_format) is str and tip["source_format"] == source_format and
             tip["renderer_ref"] == renderer_ref and tip["source_sha256"] == _bytes_digest(source) and
             tip["design_sha256"] == _bytes_digest(design), "source design or renderer changed")
    _require(type(format) is str and tip["format"] == format and
             tip["artifact_sha256"] == _bytes_digest(artifact) and
             tip["preview_sha256"] == _bytes_digest(preview), "document or preview changed")
    return {"schema": 1, "version_ref": expected_tip, "job_ref": job_ref,
            "profile_ref": current_profile_ref, "artifact_sha256": tip["artifact_sha256"],
            "preview_sha256": tip["preview_sha256"], "format": format,
            "source_sha256": tip["source_sha256"], "design_sha256": tip["design_sha256"],
            "source_format": source_format, "renderer_ref": renderer_ref,
            "state": "exact_bytes_match", "publication_or_submission_authority": False}
