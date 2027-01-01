"""Fictional records for the separation of candidate documents and private review."""

import json
import tempfile
import unittest
from pathlib import Path

from job_pipeline.agents import ApplicationAgent, MatchAnalysis
from job_pipeline.assistant import AssistantResponse, ConversationService, _document_reply
from job_pipeline.jobs import Job
from job_pipeline.matching import MatchResult
from job_pipeline.tailoring import build_tailoring_plan
from job_pipeline.tool_broker import ToolBroker


EVIDENCE = [
    "North River College | Coursework in accounting (no degree)",
    "Residential security | Hillcrest University (site)",
    "Coordinated fire-safety training from 2020–2023.",
    "Did not graduate.",
]


class ApplicationProseTests(unittest.TestCase):
    def setUp(self):
        self.job = Job(
            id="testjob123", title="Coordinator", company="Example",
            url="https://example.test/jobs/1", location="", work_mode="",
            employment_type="", posted_date="", salary="", description="",
        )
        self.match = MatchResult(
            job_id=self.job.id, deterministic_score=85, final_score=85,
            fit_label="strong", recommendation="apply", components={},
            matched_evidence=EVIDENCE.copy(), gaps=["Internal qualification question"],
        )

    def test_summary_and_bullets_use_only_evidence(self):
        plan = build_tailoring_plan(self.job, self.match, {
            "recommendations": ["Internal editor recommendation"],
            "injectable_keywords": ["Unsupported credential"],
        })
        self.assertEqual(self.match.matched_evidence, EVIDENCE)
        self.assertEqual(plan["summary_focus"], plan["evidence_bullets"][:2])
        self.assertEqual(plan["gaps_to_address_truthfully"], self.match.gaps)
        self.assertEqual(plan["do_not_add_without_resume_evidence"], ["Unsupported credential"])
        self.assert_highlights("\n".join(plan["evidence_bullets"]))

    def assert_highlights(self, text):
        self.assertIn("Hillcrest University", text)
        self.assertIn("Coursework in accounting", text)
        self.assertIn("2020 to 2023", text)
        self.assertNotRegex(text.lower(), r"degree|graduate|\(site\)|internal|unsupported|stale|[-–—]")

    def test_packet_rebuilds_copy_from_source_and_preserves_required_answers(self):
        analysis = MatchAnalysis.from_dict({
            "matched_evidence": EVIDENCE.copy(),
            "tailoring": {"summary_focus": ["Stale draft"], "evidence_bullets": ["Stale draft"]},
            "gaps": self.match.gaps,
        })
        profile = {
            "contact": {"first_name": "Example", "last_name": "River-Lake"},
            "standard_answers": {"additional_information": "Did not graduate."},
            "eligibility": {"authorized_to_work_us": False, "requires_sponsorship": True},
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original = root / "Original.txt"
            original.write_text(EVIDENCE[0], encoding="utf-8")
            draft = ApplicationAgent().prepare(self.job, analysis, profile, original, root / "Private")
            packet = json.loads(Path(draft.packet_path).read_text(encoding="utf-8"))
            text = Path(draft.highlights_path).read_text(encoding="utf-8")
            self.assert_highlights(text)
            self.assertEqual(text.count("• "), 3)
            self.assertEqual(original.read_text(encoding="utf-8"), EVIDENCE[0])
            self.assertEqual(packet["highlights_path"], draft.highlights_path)
            self.assertEqual(packet["match"]["matched_evidence"], EVIDENCE)
            self.assertNotIn("Stale draft", draft.tailoring_notes)
            fields = packet["form_answer_catalog"]["known_fields"]
            self.assertEqual(fields["additional_information"], "Did not graduate.")
            self.assertFalse(fields["work_authorization"])
            self.assertTrue(fields["requires_sponsorship"])
            self.assertEqual(fields["last_name"], "River-Lake")
            self.assertEqual(packet["approval"], "pending")
            self.assertFalse(packet["external_submission_performed"])
            self.assertNotIn("upload_paths", packet["candidate"])
            repeat = ApplicationAgent().prepare(self.job, analysis, profile, original, root / "Private")
            self.assertEqual(repeat.highlights_path, draft.highlights_path)
            Path(draft.highlights_path).write_text("Personal edit", encoding="utf-8")
            revised = ApplicationAgent().prepare(self.job, analysis, profile, original, root / "Private")
            self.assertEqual(Path(draft.highlights_path).read_text(encoding="utf-8"), "Personal edit")
            self.assertEqual(Path(revised.highlights_path).read_text(encoding="utf-8"), text)
            analysis.matched_evidence = ["Did not graduate."]
            updated = ApplicationAgent().prepare(self.job, analysis, profile, original, root / "Private")
            self.assertEqual(updated.highlights_path, "")

    def test_assistant_applies_rules_to_final_output_without_touching_private_review(self):
        class Provider:
            def complete(self, request):
                self.request = request
                return AssistantResponse(
                    "Internal notes\n<candidate_document>" + "\n".join(EVIDENCE)
                    + "</candidate_document>\nInternal editor recommendation"
                )

        provider = Provider()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            service = ConversationService(
                root / "assistant.sqlite3", root / "attachments",
                providers={"local": provider}, broker=ToolBroker(),
            )
            try:
                thread = service.create_conversation("local", "test")
                service.enqueue(thread.id, "Revise my résumé")
                self.assertEqual(service.run_next(thread.id).status, "completed")
                self.assertEqual(provider.request.messages[0]["role"], "system")
                self.assertIn("coursework", provider.request.messages[0]["content"])
                self.assert_highlights(service.messages(thread.id)[-1].content)
            finally:
                service.close()
        self.assert_highlights(_document_reply("Draft a cover letter", "\n".join(EVIDENCE)))
        review = "Did not graduate. Ask which courses were completed."
        self.assertEqual(_document_reply("Review my source records", review), review)
        self.assertNotIn("private", _document_reply("Edit my CV", "<candidate_document>private"))
        blocks = "<candidate_document>One</candidate_document>private<candidate_document>Two</candidate_document>"
        self.assertEqual(_document_reply("Edit both", blocks), "One\n\nTwo")
        malformed = "<candidate_document>private" + blocks
        self.assertNotIn("private", _document_reply("Edit both", malformed))
