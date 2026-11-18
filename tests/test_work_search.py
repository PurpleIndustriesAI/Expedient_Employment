import tempfile
import unittest
from pathlib import Path

from job_pipeline.storage import JobStore, claim_week_ending


class WorkSearchLogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = JobStore(Path(self.tmp.name) / "jobs.sqlite3")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_claim_week_runs_sunday_to_saturday(self):
        self.assertEqual(claim_week_ending("2026-11-01"), "2026-11-07")  # Sunday
        self.assertEqual(claim_week_ending("2026-11-05"), "2026-11-07")
        self.assertEqual(claim_week_ending("2026-11-07"), "2026-11-07")  # Saturday
        self.assertEqual(claim_week_ending("2026-11-08"), "2026-11-14")

    def test_duplicate_entries_are_ignored(self):
        entry = dict(kind="other", activity_date="2026-11-05", description="WorkSource plan meeting")
        self.assertTrue(self.store.add_work_search(**entry))
        self.assertFalse(self.store.add_work_search(**entry))
        self.assertEqual(len(self.store.work_search("2026-11-07")), 1)

    def test_direct_contact_requires_employer(self):
        with self.assertRaises(ValueError):
            self.store.add_work_search(kind="direct_contact", activity_date="2026-11-05")

    def test_marking_applied_logs_a_direct_contact(self):
        now = "2026-11-05T00:00:00+00:00"
        self.store.connection.execute(
            "INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("j1", "https://up.jobs/x", "Assistant Signal Person", "Union Pacific", "Hermiston, OR",
             "onsite", "full-time", "", "", "", "test", None, "[]", "[]", "[]", "{}", now, now),
        )
        self.store.connection.execute(
            "INSERT INTO applications VALUES ('j1', 'ready_to_apply', '', ?)", (now,)
        )
        self.store.set_status("j1", "applied", metadata={"activity_date": "2026-11-06"})
        rows = self.store.work_search("2026-11-07")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kind"], "direct_contact")
        self.assertEqual(rows[0]["employer"], "Union Pacific")
        self.assertEqual(rows[0]["job_title"], "Assistant Signal Person")
        self.assertEqual(rows[0]["contact_method"], "Online application")

    def test_direct_contact_ignores_unconfirmed_or_prefix_duplicate_for_same_employer_and_day(self):
        self.assertTrue(
            self.store.add_work_search(
                kind="direct_contact",
                activity_date="2026-11-15",
                employer="Datacor",
                job_title="Software Engineer",
            )
        )
        self.assertFalse(
            self.store.add_work_search(
                kind="direct_contact",
                activity_date="2026-11-15",
                employer="Datacor",
                job_title="unconfirmed",
            )
        )
        self.assertTrue(
            self.store.add_work_search(
                kind="direct_contact",
                activity_date="2026-11-15",
                employer="Affirm",
                job_title="Software Engineer I, Fullstack (Search)",
            )
        )
        self.assertFalse(
            self.store.add_work_search(
                kind="direct_contact",
                activity_date="2026-11-15",
                employer="Affirm",
                job_title="Software Engineer I, Fullstack",
            )
        )
        self.assertTrue(
            self.store.add_work_search(
                kind="direct_contact",
                activity_date="2026-11-15",
                employer="Microsoft",
                job_title="Azure role",
            )
        )
        self.assertTrue(
            self.store.add_work_search(
                kind="direct_contact",
                activity_date="2026-11-15",
                employer="Microsoft",
                job_title="Xbox role",
                contact_method="Online, Lever, applied by Orion, sent from sent from",
            )
        )
        rows = self.store.work_search("2026-11-21")
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[-1]["contact_method"], "Online, Lever, applied by Orion")


if __name__ == "__main__":
    unittest.main()
