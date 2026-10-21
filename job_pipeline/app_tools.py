"""Broker specifications for bounded pipeline runs and local application drafts."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .career import review_resume, prepare_interview, check_draft, feedback_answer
from .benefits import (
    NEEDS,
    PROGRAMS,
    build_form_packet,
    build_packet,
    find_programs,
    get_program,
    load_benefits_profile,
    write_packet,
)
from .integrations.browser_use_runner import BrowserUseRunner
from .tool_broker import ToolContext, ToolPolicy, ToolResult, ToolSpec
from .util import redact_secrets, write_json


Runner = Callable[..., subprocess.CompletedProcess[str]]
PROVIDER_ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]{0,71}$")
CONTROL_PROVIDER_ENV_KEYS = {
    "EXPEDIENT_PROVIDER_URL",
    "EXPEDIENT_PROVIDER_KEY_ENV",
    "FREECHAIN_ACCESS_KEY",
    "CODEXCREW_PROXY_SECRET",
    "KIROCREW_PROXY_SECRET",
}


@dataclass(frozen=True)
class PipelineCommandResult:
    """Bounded subprocess status returned to a tool caller."""

    status: str
    exit_code: int
    output: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "exit_code": self.exit_code,
            "output": self.output,
        }


class JobPipelineToolAdapter:
    """Expose fixed non-submitting job pipeline commands to the tool broker."""

    def __init__(
        self,
        project_root: Path,
        *,
        python_binary: str | Path | None = None,
        runner: Runner | None = None,
        max_output_bytes: int = 131_072,
    ):
        self.project_root = Path(project_root).resolve()
        self.python_binary = str(python_binary or os.environ.get("PYTHON_EXE") or sys.executable)
        self.runner = runner or subprocess.run
        self.max_output_bytes = max(4096, int(max_output_bytes))

    def _run(self, command: list[str], *, timeout_seconds: float) -> PipelineCommandResult:
        arguments = [self.python_binary, "-m", "job_pipeline", *command]
        child_environment = dict(os.environ)
        credential_env = child_environment.get("EXPEDIENT_PROVIDER_KEY_ENV", "").strip().upper()
        blocked = set(CONTROL_PROVIDER_ENV_KEYS)
        if PROVIDER_ENV_NAME.fullmatch(credential_env):
            blocked.add(credential_env)
        child_environment = {
            key: value
            for key, value in child_environment.items()
            if key.upper() not in blocked
        }
        child_environment.update({
            "PYTHONPATH": str(Path(__file__).resolve().parent.parent),
            "EXPEDIENT_PROJECT_ROOT": str(self.project_root),
            "PYTHONUNBUFFERED": "1",
        })
        if os.environ.get('CODEXCREW_APP_NAME') == 'expedient-employment':
            child_environment['EXPEDIENT_BROWSER_DRIVER'] = 'llm-browser'
        try:
            completed = self.runner(
                arguments,
                cwd=str(self.project_root),
                env=child_environment,
                shell=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=max(1.0, min(float(timeout_seconds), 900.0)),
                check=False,
                creationflags=(subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name == 'nt' else 0,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f"Job pipeline command could not complete: {exc}") from exc
        output = redact_secrets(f"{completed.stdout}\n{completed.stderr}").strip()
        if len(output.encode("utf-8")) > self.max_output_bytes:
            raise RuntimeError("Job pipeline output exceeded the tool cap.")
        return PipelineCommandResult(
            status="ok" if completed.returncode == 0 else "failed",
            exit_code=int(completed.returncode),
            output=output,
        )

    @staticmethod
    def _document_path(raw_path: str, label: str, suffix: str) -> Path:
        path = Path(raw_path).expanduser().resolve()
        if path.suffix.casefold() != suffix or not path.is_file():
            raise ValueError(f"{label} must be an existing {suffix} file.")
        return path

    def tool_specs(self) -> tuple[ToolSpec, ...]:
        """Return unattended pipeline and local draft tool contracts."""
        def run_pipeline(arguments: dict[str, Any], _context: ToolContext) -> ToolResult:
            result = self._run(
                [
                    "run",
                    "--max-jobs", str(arguments["max_jobs"]),
                    "--concurrency", str(arguments["concurrency"]),
                    "--min-score", str(arguments["min_score"]),
                    "--output-json",
                ],
                timeout_seconds=900,
            )
            if result.status != "ok":
                return ToolResult(data=result.to_dict(), summary=f"Pipeline run: {result.status}")
            try:
                payload = json.loads(result.output)
            except (json.JSONDecodeError, TypeError) as exc:
                raise RuntimeError("Job pipeline returned an invalid structured result.") from exc
            if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
                raise RuntimeError("Job pipeline result did not include job summaries.")
            payload["exit_code"] = result.exit_code
            saved = int(payload.get("saved", len(payload["jobs"])))
            noun = "job" if saved == 1 else "jobs"
            return ToolResult(
                data=payload,
                summary=f"Pipeline run: {result.status}, {saved} {noun} saved",
            )

        def prepare_draft(arguments: dict[str, Any], _context: ToolContext) -> ToolResult:
            job_id = str(arguments["job_id"])
            if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", job_id):
                raise ValueError("Draft job identifier is invalid.")
            resume = self._document_path(str(arguments["resume_path"]), "Resume", ".docx")
            profile = self._document_path(
                str(arguments["application_profile_path"]),
                "Application profile",
                ".json",
            )
            result = self._run(
                [
                    "agent-c",
                    job_id,
                    "--resume", str(resume),
                    "--application-profile", str(profile),
                ],
                timeout_seconds=180,
            )
            return ToolResult(data=result.to_dict(), summary=f"Application draft: {result.status}")

        def find_benefits(arguments: dict[str, Any], _context: ToolContext) -> ToolResult:
            programs = find_programs(arguments.get("needs", ()), county=arguments.get("county", ""))
            return ToolResult(
                data=[program.to_dict() for program in programs],
                summary=f"Benefit programs: {len(programs)} found",
            )

        def prepare_benefits(arguments: dict[str, Any], _context: ToolContext) -> ToolResult:
            packet = build_packet(
                arguments["program_ids"],
                county=arguments.get("county", ""),
                court_date=arguments.get("court_date", ""),
            )
            json_path, markdown_path = write_packet(packet, self.project_root / "data" / "benefits")
            packet["files"] = {"json": str(json_path), "markdown": str(markdown_path)}
            return ToolResult(data=packet, summary=f"Benefits checklist: {markdown_path.name}")

        def plan_benefits_form(arguments: dict[str, Any], _context: ToolContext) -> ToolResult:
            program_id = str(arguments["program_id"])
            get_program(program_id)
            profile = load_benefits_profile(
                Path(str(arguments["profile_path"])).expanduser().resolve()
            )
            work_dir = self.project_root / "data" / "benefits"
            packet_path = build_form_packet(program_id, profile, work_dir / "forms")
            runner = BrowserUseRunner(packet_path)
            approval = work_dir / "approvals" / f"{program_id}.json"
            runner.write_approval_template(approval)
            plan = runner.plan("fill_only", approval)
            plan_output = work_dir / "form_plans" / f"{program_id}.json"
            plan_output.parent.mkdir(parents=True, exist_ok=True)
            write_json(plan_output, plan.to_dict())
            return ToolResult(
                data={
                    **plan.to_dict(),
                    "approval_template": str(approval),
                    "unresolved_questions": list(runner.packet.get("unresolved_questions", [])),
                },
                summary=f"Benefits form plan ({program_id}): {plan.approval_status}",
            )

        return (
            ToolSpec(
                name="career.resume.review",
                description="Review supplied resume text against a role and posting. Returns writing findings and possible evidence matches, never verified eligibility. No files or network are accessed.",
                policy=ToolPolicy.READ,
                input_schema={"type": "object", "properties": {
                    "resume_text": {"type": "string", "minLength": 1, "maxLength": 32000},
                    "job_description": {"type": "string", "maxLength": 32000},
                    "target_role": {"type": "string", "maxLength": 200}},
                    "required": ["resume_text"], "additionalProperties": False},
                handler=lambda args, _ctx: ToolResult(data=review_resume(**args), summary="Resume review prepared. Facts need review."),
            ),
            ToolSpec(
                name="career.interview.prepare",
                description="Prepare twelve role based practice questions, an evidence map and a review rubric. Ask next_question and wait for the answer. Never invent candidate stories.",
                policy=ToolPolicy.READ,
                input_schema={"type": "object", "properties": {
                    "role": {"type": "string", "minLength": 1, "maxLength": 200},
                    "job_description": {"type": "string", "minLength": 1, "maxLength": 32000},
                    "evidence": {"type": "array", "maxItems": 20, "items": {"type": "string", "minLength": 1, "maxLength": 2000}}},
                    "required": ["role", "job_description", "evidence"], "additionalProperties": False},
                handler=lambda args, _ctx: ToolResult(data=prepare_interview(**args), summary="Interview practice prepared. Ask one question."),
            ),
            ToolSpec(
                name="career.interview.feedback",
                description="Coach one practice answer. Reports missing story parts, ownership, length, filler words and numbers absent from evidence. Ask the person for facts. Never write the answer for them.",
                policy=ToolPolicy.READ,
                input_schema={"type": "object", "properties": {
                    "question": {"type": "string", "minLength": 1, "maxLength": 500},
                    "answer": {"type": "string", "minLength": 1, "maxLength": 8000},
                    "evidence": {"type": "array", "maxItems": 20, "items": {"type": "string", "minLength": 1, "maxLength": 2000}}},
                    "required": ["question", "answer"], "additionalProperties": False},
                handler=lambda args, _ctx: ToolResult(data=feedback_answer(**args), summary="Answer feedback prepared. Ask for missing facts."),
            ),
            ToolSpec(
                name="career.draft.check",
                description="Check supplied prose and metrics against supplied evidence. Suggest plain punctuation while preserving URLs, code and quotations. Human factual review remains required.",
                policy=ToolPolicy.READ,
                input_schema={"type": "object", "properties": {
                    "draft": {"type": "string", "minLength": 1, "maxLength": 32000},
                    "evidence": {"type": "array", "maxItems": 20, "items": {"type": "string", "minLength": 1, "maxLength": 2000}}},
                    "required": ["draft", "evidence"], "additionalProperties": False},
                handler=lambda args, _ctx: ToolResult(data=check_draft(**args), summary="Draft checked. Personal claims still need review."),
            ),
            ToolSpec(
                name="benefits.programs.find",
                description=(
                    "Find public-benefit programs (SNAP/EBT food, Section 8, OHP health, "
                    "eviction prevention, rent and utility help, cash aid, legal aid) with "
                    "official apply links, phones, hours, and document checklists. Read only."
                ),
                policy=ToolPolicy.READ,
                input_schema={
                    "type": "object",
                    "properties": {
                        "needs": {
                            "type": "array",
                            "items": {"type": "string", "enum": list(NEEDS)},
                            "maxItems": len(NEEDS),
                        },
                        "county": {"type": "string", "maxLength": 40},
                    },
                    "additionalProperties": False,
                },
                handler=find_benefits,
            ),
            ToolSpec(
                name="benefits.checklist.prepare",
                description=(
                    "Write a local combined checklist for chosen benefit programs, flagging an "
                    "eviction court date. Stores no personal identifiers and never submits."
                ),
                policy=ToolPolicy.LOCAL_WRITE,
                input_schema={
                    "type": "object",
                    "properties": {
                        "program_ids": {
                            "type": "array",
                            "items": {"type": "string", "enum": [p.id for p in PROGRAMS]},
                            "maxItems": len(PROGRAMS),
                        },
                        "county": {"type": "string", "maxLength": 40},
                        "court_date": {"type": "string", "maxLength": 10},
                    },
                    "required": ["program_ids"],
                    "additionalProperties": False,
                },
                handler=prepare_benefits,
            ),
            ToolSpec(
                name="benefits.form.plan",
                description=(
                    "Plan an approval-gated fill_only browser session for one benefit "
                    "program's official form, using a consent-gated household profile. "
                    "Writes the form packet, an approval receipt template, and a dry-run "
                    "plan under data/benefits. This never opens a browser and never submits."
                ),
                policy=ToolPolicy.LOCAL_WRITE,
                input_schema={
                    "type": "object",
                    "properties": {
                        "program_id": {"type": "string", "enum": [p.id for p in PROGRAMS]},
                        "profile_path": {"type": "string", "minLength": 1, "maxLength": 1024},
                    },
                    "required": ["program_id", "profile_path"],
                    "additionalProperties": False,
                },
                handler=plan_benefits_form,
            ),
            ToolSpec(
                name="jobs.pipeline.run",
                description=(
                    "Discover, extract, score, store, and report a bounded batch of jobs. "
                    "Returns the current run's job titles, companies, locations, scores, and URLs "
                    "so the assistant can summarize them directly. This never submits an application."
                ),
                policy=ToolPolicy.LOCAL_WRITE,
                input_schema={
                    "type": "object",
                    "properties": {
                        "max_jobs": {"type": "integer", "minimum": 1, "maximum": 500},
                        "concurrency": {"type": "integer", "minimum": 1, "maximum": 4},
                        "min_score": {"type": "number", "minimum": 0, "maximum": 100},
                    },
                    "required": ["max_jobs", "concurrency", "min_score"],
                    "additionalProperties": False,
                },
                handler=run_pipeline,
                timeout_seconds=910,
                max_output_bytes=self.max_output_bytes,
            ),
            ToolSpec(
                name="jobs.application.prepare_draft",
                description=(
                    "Prepare a truthful local application packet from a reviewed Agent B "
                    "handoff. This never fills or submits an employer form."
                ),
                policy=ToolPolicy.EXTERNAL_DRAFT,
                input_schema={
                    "type": "object",
                    "properties": {
                        "job_id": {"type": "string", "minLength": 8, "maxLength": 80},
                        "resume_path": {"type": "string", "minLength": 1, "maxLength": 1024},
                        "application_profile_path": {
                            "type": "string", "minLength": 1, "maxLength": 1024
                        },
                    },
                    "required": ["job_id", "resume_path", "application_profile_path"],
                    "additionalProperties": False,
                },
                handler=prepare_draft,
                timeout_seconds=190,
                max_output_bytes=self.max_output_bytes,
            ),
        )
