"""Tests for the public-benefit catalog, checklist packets, and brokered tools."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from job_pipeline.app_tools import JobPipelineToolAdapter
from job_pipeline.benefits import (
    PROGRAMS,
    build_benefit_answer_catalog,
    build_form_packet,
    build_packet,
    find_programs,
    load_benefits_profile,
    render_markdown,
    write_packet,
)
from job_pipeline.cli import main
from job_pipeline.integrations.browser_use_runner import (
    BrowserUseError,
    BrowserUseRunner,
    packet_sha256,
)
from job_pipeline.tool_broker import InvalidToolArgumentsError, ToolBroker, ToolContext


def _demo_profile(consent: bool = True) -> dict:
    return {
        "contact": {
            "first_name": "Demo",
            "last_name": "Candidate",
            "date_of_birth": "1980-01-01",
            "email": "demo@example.test",
            "phone": "555-0100",
            "street": "1 Fictional Street",
            "city": "Example City",
            "state": "OR",
            "zip": "00000",
        },
        "household": {"size": 1},
        "housing": {"rent_amount": 1200, "landlord_name": "", "landlord_phone": ""},
        "income": {"monthly_amount": 0},
        "upload_paths": [],
        "consents": {"use_household_data_for_benefit_forms": consent},
    }


def _approve(receipt_path: Path, action: str = "fill_only") -> None:
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    receipt.update({
        "decision": "approved",
        "allowed_action": action,
        "approved_by": "test reviewer",
        "approved_at": now.isoformat(),
        "expires_at": (now + timedelta(hours=1)).isoformat(),
    })
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")


class BenefitsTests(unittest.TestCase):
    def test_catalog_covers_requested_programs_with_official_routes(self) -> None:
        ids = {program.id for program in PROGRAMS}
        self.assertTrue({"snap", "section8", "ohp", "capeco-eviction", "eocco-hrsn", "liheap"} <= ids)
        for program in PROGRAMS:
            self.assertTrue(program.apply.startswith("https://"), program.id)
            self.assertTrue(program.phones, program.id)
            self.assertEqual(program.to_dict()["directory_region"], "US-OR")
            self.assertEqual(program.to_dict()["contact_checked_on"], "2026-12-31")

    def test_eviction_need_puts_urgent_help_first_and_filters_county(self) -> None:
        programs = find_programs(["eviction"], county="Umatilla County")
        self.assertEqual(programs[0].urgency, 1)
        self.assertIn("capeco-eviction", [p.id for p in programs])
        self.assertNotIn("capeco-eviction", [p.id for p in find_programs(["eviction"], county="Multnomah")])
        with self.assertRaises(ValueError):
            find_programs(["crypto"])

    def test_packet_flags_court_date_and_never_submits(self) -> None:
        packet = build_packet(["capeco-eviction", "snap"], court_date="2026-10-24", today=date(2026, 10, 19))
        self.assertEqual(packet["status"], "awaiting_review")
        self.assertFalse(packet["external_submission_performed"])
        self.assertEqual(packet["days_to_court"], 5)
        self.assertIn("Attend it", packet["warnings"][0])
        self.assertTrue(any("legal-aid-eviction" in w for w in packet["warnings"]))
        with self.assertRaises(ValueError):
            build_packet(["snap"], court_date="10/24/2026")
        with self.assertRaises(ValueError):
            build_packet(["unknown"])

    def test_packet_contact_and_program_detail_dates_are_distinct(self) -> None:
        packet = build_packet(["snap"])
        self.assertEqual(packet["contact_checked_on"], "2026-12-31")
        self.assertEqual(packet["program_detail_checked_on"], "2026-10-19")
        self.assertIn("Contacts were checked on 2026-12-31", packet["note"])
        self.assertIn("Program details were last checked on 2026-10-19", packet["note"])
        self.assertNotIn("Contacts were checked on 2026-10-19", packet["note"])
        self.assertIn(packet["note"], render_markdown(packet))
        self.assertFalse(packet["external_submission_performed"])

    def test_packet_files_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            json_path, markdown_path = write_packet(build_packet(["section8"]), Path(temp))
            self.assertEqual(json.loads(json_path.read_text(encoding="utf-8"))["programs"][0]["id"], "section8")
            self.assertIn("- [ ]", markdown_path.read_text(encoding="utf-8"))
            self.assertEqual(main(["benefits", "packet", "snap", "ohp", "--output-dir", temp]), 0)
            self.assertEqual(main(["benefits", "list", "--need", "food"]), 0)

    def test_brokered_benefit_tools(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            broker = ToolBroker(list(JobPipelineToolAdapter(Path(temp)).tool_specs()))
            context = ToolContext(actor="assistant", request_id="benefits-test")
            found = broker.invoke("benefits.programs.find", {"needs": ["housing"]}, context)
            self.assertIn("section8", [p["id"] for p in found.data])
            prepared = broker.invoke("benefits.checklist.prepare", {"program_ids": ["liheap"]}, context)
            self.assertTrue(Path(prepared.data["files"]["markdown"]).is_file())

    def test_benefit_answer_catalog_maps_known_fields_and_routes_sensitive_to_human(self) -> None:
        catalog = build_benefit_answer_catalog(_demo_profile())
        fields = catalog["known_fields"]
        self.assertEqual(fields["full_name"], "Demo Candidate")
        self.assertEqual(fields["zip"], "00000")
        self.assertEqual(fields["household_size"], 1)
        self.assertEqual(fields["rent_amount"], 1200)
        for topic in ("signature", "legal_attestation", "social_security_number"):
            self.assertIn(topic, catalog["manual_only_topics"])
        self.assertEqual(catalog["unknown_field_policy"], "pause_and_request_human_answer")

    def test_benefits_profile_requires_consent(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "profile.json"
            path.write_text(json.dumps(_demo_profile(consent=False)), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_benefits_profile(path)
            path.write_text(json.dumps(_demo_profile(consent=True)), encoding="utf-8")
            self.assertEqual(load_benefits_profile(path)["household"]["size"], 1)

    def test_form_packet_is_runner_compatible_and_never_auto_submits(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            packet_path = build_form_packet("snap", _demo_profile(), Path(temp))
            packet = json.loads(packet_path.read_text(encoding="utf-8"))
            self.assertEqual(packet["job"]["id"], "snap")
            self.assertTrue(packet["job"]["url"].startswith("https://"))
            self.assertFalse(packet["candidate"]["resume_required"])
            self.assertFalse(packet["external_submission_performed"])
            self.assertTrue(packet["review_required"])
            self.assertEqual(packet["unresolved_questions"], [])
            self.assertEqual(packet["benefit_program"]["id"], "snap")
            incomplete = _demo_profile()
            incomplete["contact"]["email"] = ""
            incomplete["household"]["size"] = None
            incomplete_path = build_form_packet("snap", incomplete, Path(temp))
            incomplete_packet = json.loads(incomplete_path.read_text(encoding="utf-8"))
            self.assertIn("contact.email", incomplete_packet["unresolved_questions"])
            self.assertIn("household.size", incomplete_packet["unresolved_questions"])

    def test_form_packet_gates_fill_and_submit(self) -> None:
        """Benefit packets reuse the runner: blocked submit when answers are missing."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            incomplete = _demo_profile()
            incomplete["contact"]["email"] = ""
            packet_path = build_form_packet("snap", incomplete, root)
            approval = root / "approval.json"
            runner = BrowserUseRunner(packet_path)
            runner.write_approval_template(approval)
            plan = runner.plan("fill_and_submit", approval)
            self.assertEqual(plan.approval_status, "blocked")
            self.assertTrue(plan.blockers)
            with self.assertRaises(BrowserUseError):
                runner.validate_execution(approval, "fill_and_submit")

    def test_form_packet_fill_only_runs_without_resume_after_approval(self) -> None:
        """A resume is not required for benefit packets once the receipt is approved."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            packet_path = build_form_packet("capeco-eviction", _demo_profile(), root)
            approval = root / "approval.json"
            runner = BrowserUseRunner(packet_path)
            runner.write_approval_template(approval)
            self.assertEqual(runner.plan("fill_only", approval).approval_status, "pending")
            _approve(approval)
            self.assertEqual(runner.plan("fill_only", approval).approval_status, "approved")
            runner.validate_execution(approval, "fill_only")

    def test_benefits_fill_dry_run_and_profile_init_cli(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            profile = root / "profile.json"
            profile.write_text(json.dumps(_demo_profile()), encoding="utf-8")
            work = root / "work"
            self.assertEqual(
                main(["benefits", "fill", "snap", "--profile", str(profile), "--work-dir", str(work)]),
                0,
            )
            self.assertTrue((work / "forms" / "snap.json").is_file())
            self.assertTrue((work / "approvals" / "snap.json").is_file())
            self.assertTrue((work / "form_plans" / "snap.json").is_file())
            self.assertEqual(
                main(["benefits", "profile-init", "--output", str(root / "template.json")]),
                0,
            )
            self.assertFalse(
                json.loads((root / "template.json").read_text(encoding="utf-8"))
                ["consents"]["use_household_data_for_benefit_forms"]
            )

    def test_benefits_fill_execute_uses_the_approved_packet(self) -> None:
        """Approve after the dry run, then --execute must validate against those exact bytes."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            profile = root / "profile.json"
            profile.write_text(json.dumps(_demo_profile()), encoding="utf-8")
            work = root / "work"
            base = ["benefits", "fill", "capeco-eviction", "--profile", str(profile), "--work-dir", str(work)]
            self.assertEqual(main(base), 0)
            approval = work / "approvals" / "capeco-eviction.json"
            _approve(approval)
            with mock.patch.object(BrowserUseRunner, "execute", return_value={"status": "awaiting_review"}) as run:
                self.assertEqual(main([*base, "--execute"]), 0)
            run.assert_called_once()
            self.assertEqual(json.loads(approval.read_text(encoding="utf-8"))["decision"], "approved")

    def test_benefits_fill_dry_run_refreshes_stale_pending_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            profile = root / "profile.json"
            profile.write_text(json.dumps(_demo_profile()), encoding="utf-8")
            work = root / "work"
            base = ["benefits", "fill", "snap", "--profile", str(profile), "--work-dir", str(work)]
            self.assertEqual(main(base), 0)
            approval = work / "approvals" / "snap.json"
            stale = json.loads(approval.read_text(encoding="utf-8"))
            stale["packet_sha256"] = "0" * 64
            approval.write_text(json.dumps(stale), encoding="utf-8")
            self.assertEqual(main(base), 0)
            fresh = json.loads(approval.read_text(encoding="utf-8"))
            packet = work / "forms" / "snap.json"
            self.assertEqual(fresh["packet_sha256"], packet_sha256(packet))

    def test_brokered_form_plan_tool(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            profile = root / "profile.json"
            profile.write_text(json.dumps(_demo_profile()), encoding="utf-8")
            adapter = JobPipelineToolAdapter(root)
            broker = ToolBroker(list(adapter.tool_specs()))
            context = ToolContext(actor="assistant", request_id="benefits-form-test")
            planned = broker.invoke(
                "benefits.form.plan",
                {"program_id": "liheap", "profile_path": str(profile)},
                context,
            )
            self.assertEqual(planned.data["approval_status"], "pending")
            self.assertEqual(planned.data["requested_action"], "fill_only")
            self.assertTrue(Path(planned.data["approval_template"]).is_file())
            with self.assertRaises(InvalidToolArgumentsError):
                broker.invoke(
                    "benefits.form.plan",
                    {"program_id": "unknown-program", "profile_path": str(profile)},
                    context,
                )


if __name__ == "__main__":
    unittest.main()
