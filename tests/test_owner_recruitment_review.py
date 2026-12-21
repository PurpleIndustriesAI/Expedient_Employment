"""Synthetic tests for owner selected private drafting and coverage, Astra 6.2."""
from __future__ import annotations

import hashlib
import json
import zipfile
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from job_pipeline.handoff import build_agent_c_handoff
from job_pipeline.jobs import job_from_fixture
from job_pipeline.matching import score_job
from job_pipeline.recruitment_review import OwnerRecruitmentReview
from job_pipeline.service import ControlApplication
from job_pipeline.storage import JobStore
from job_pipeline.util import write_json


SOURCE = Path(__file__).resolve().parents[1]


class OwnerRecruitmentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = OwnerRecruitmentReview(self.root)
        self.job = job_from_fixture({
            "url": "https://careers.example.test/role",
            "title": "Recruiting coordinator",
            "company": "Synthetic employer",
            "location": "Remote",
            "description": "Responsibilities include interview scheduling and working with Workday.",
            "required_skills": ["interview scheduling", "Workday", "workday", "<div hidden>Internal fixture</div>"],
        })
        self.profile = json.loads((SOURCE / "tests/fixtures/sample_profile.json").read_text())
        write_json(self.root / "config/profile.json", self.profile)
        write_json(self.root / "data/application_profile.json", {
            "consents": {"use_contact_for_applications": True},
            "contact": {"first_name": "Synthetic"},
            "eligibility": {"authorized_to_work_us": True, "requires_sponsorship": False},
        })
        with JobStore(self.project.database) as store:
            store.upsert_job(self.job)
        self.resume = self.root / "fixture.docx"
        with zipfile.ZipFile(self.resume, "w") as fixture:
            fixture.writestr("word/document.xml", "<fixture>Synthetic selection</fixture>")
        self._save_review()

    def _save_review(self, age_hours=0):
        now = (datetime.now(timezone.utc) - timedelta(hours=age_hours)).isoformat()
        record = {"job_id": self.job.id, "url": self.job.url, "title": self.job.title,
                  "company": self.job.company, "geography_eligible": True, "analysis": {
                      "score": 80.0, "recommendation": "apply", "live_verified": True, "direct_domain_verified": True,
                      "verified_at": now, "freshness": {"fresh": True},
                      "matched_skills": ["Not a real candidate skill"],
                  }}
        write_json(self.root / "data/agent_b_reviews.json", {
            "records": [record], "agent_c_handoffs": [build_agent_c_handoff(record, created_at=now)],
        })

    def _selection(self):
        return {"job_id": self.job.id, "role_fingerprint": self.project.coverage(self.job.id)["role_fingerprint"],
                "resume_path": str(self.resume), "resume_sha256": hashlib.sha256(self.resume.read_bytes()).hexdigest()}

    def _packet_path(self):
        return self.root / "data/application_packets" / (self.job.id + ".json")

    def test_coverage_uses_current_documented_profile_and_never_uploads_or_writes(self):
        initial = self.project.database.stat().st_mtime_ns
        with patch("socket.socket", side_effect=AssertionError("network attempted")):
            status, value = ControlApplication(None, None, None, self.project).get(
                "/v1/owner-recruitment/roles/" + self.job.id
            )
        self.assertEqual(status, 200)
        self.assertEqual(value["fit_score"], score_job(self.job, self.profile).deterministic_score)
        self.assertEqual(value["stated_total"], 2)
        self.assertEqual(value["stated_matched"], ["interview scheduling"])
        self.assertEqual(value["stated_missing"], ["Workday"])
        self.assertEqual(initial, self.project.database.stat().st_mtime_ns)
        self.assertNotIn("consents", repr(value))
        self.assertFalse(self._packet_path().exists())

    def test_unknown_without_requirements_or_reviewed_profile(self):
        self.job.required_skills = []
        with JobStore(self.project.database) as store:
            store.upsert_job(self.job)
        self.assertIsNone(self.project.coverage(self.job.id)["stated_total"])
        (self.root / "config/profile.json").unlink()
        self.assertFalse(self.project.coverage(self.job.id)["available"])
        self.assertIsNone(self.project.coverage(self.job.id)["fit_score"])

    def test_interrupted_receipt_recovery_is_local_idempotent_and_has_no_fabricated_claims(self):
        selection = self._selection()
        control = ControlApplication(None, None, None, self.project)
        with patch("socket.socket", side_effect=AssertionError("network attempted")):
            with patch("job_pipeline.cli._transition_application", side_effect=RuntimeError("simulated interruption")):
                with self.assertRaisesRegex(RuntimeError, "simulated interruption"):
                    control.post("/v1/owner-recruitment/prepare", selection)
            original = self._packet_path().read_bytes()
            resumed = OwnerRecruitmentReview(self.root)  # new service instance, same persisted outcome
            recovered = resumed.prepare(selection)
            repeated = resumed.prepare(selection)

        self.assertEqual(recovered, repeated)
        self.assertEqual(recovered["status"], "needs_information")
        self.assertFalse(recovered["submitted"])
        self.assertNotIn("resume_path", recovered)
        self.assertEqual(self._packet_path().read_bytes(), original)
        packet = json.loads(original)
        self.assertTrue(packet["review_required"])
        self.assertFalse(packet["external_submission_performed"])
        self.assertNotIn("Not a real candidate skill", repr(packet))
        with JobStore(resumed.database) as store:
            events = store.application_events(self.job.id)
            self.assertEqual(len([event for event in events if event["metadata"].get("draft_operation_id")]), 1)
            self.assertEqual(store.connection.execute("SELECT COUNT(*) FROM work_search").fetchone()[0], 0)

    def test_stale_wrong_role_or_undesired_input_never_creates_packet(self):
        original = self._selection()
        with self.assertRaisesRegex(ValueError, "Unexpected draft request fields"):
            self.project.prepare({**original, "submit": True})
        with self.assertRaisesRegex(ValueError, "local DOCX"):
            self.project.prepare({**original, "resume_path": "relative-file.docx"})
        with self.assertRaisesRegex(ValueError, "changed"):
            self.project.prepare({**original, "role_fingerprint": "a" * 64})
        with self.assertRaisesRegex(ValueError, "selected résumé changed"):
            self.project.prepare({**original, "resume_sha256": "a" * 64})
        self._save_review(age_hours=25)
        with self.assertRaisesRegex(ValueError, "expired"):
            self.project.prepare(original)
        self.assertFalse(self._packet_path().exists())

    def test_advanced_application_preserved_without_creating_packet(self):
        selection = self._selection()
        with JobStore(self.project.database) as store:
            store.set_status(self.job.id, "closed", actor="synthetic")
        with self.assertRaisesRegex(ValueError, "advanced"):
            self.project.prepare(selection)
        self.assertFalse(self._packet_path().exists())
