"""Synthetic examples of prose shown to employers."""

import unittest

from job_pipeline.candidate_prose import candidate_prose


class CandidateProseTests(unittest.TestCase):
    def check(self, original, expected, *, exact=()):
        self.assertEqual(candidate_prose(original, exact=exact), expected)
        self.assertEqual(candidate_prose(expected, exact=exact), expected)

    def test_coursework_and_work_context(self):
        for note in ("(no degree)", "[did not graduate]", ", degree not completed", "— unfinished"):
            with self.subTest(note=note):
                self.check("Example College | Coursework in accounting " + note,
                           "Example College | Coursework in accounting")
        self.check("Example College | College coursework in finance (no degree)",
                   "Example College | Coursework in finance")
        for tag in ("(site)", "[Site]", "(work site)", "(worksite)"):
            with self.subTest(tag=tag):
                self.check("Housing Assistant | Example University " + tag, "Housing Assistant | Example University")
        self.check("Completed on-site inspections.", "Completed onsite inspections.")

    def test_unsupported_claims_are_never_promoted(self):
        for note in (
            "I did not graduate.", "No degree", "degree not completed", "Didn’t graduate from college",
            "B.S. (not completed)", "Bachelor of Education | no degree",
            "A degree was not awarded.", "Master’s in accounting (incomplete)",
            "Associate degree, not yet completed", "Certificate in inspection (unfinished)",
            "Not certified in controls", "I lack formal training.", "I have no direct experience.",
            "I have limited experience with this tool.", "I am not a graduate.",
            "Private note: missing evidence", "ReviewER Note: needs verification.",
            "Not a certification", "Failed exam", "Lacks experience", "Incomplete degree",
            "Unknown Credential (unfinished)", "Graduated: No", "No-degree", "did\tnot  graduate",
            "Bachelor of Arts\n(not completed)", "No bachelor’s degree", "No 4-year degree",
            "I may not meet all requirements.", "Internal notes: reconsider this role.",
            "I am unqualified for this role.", "I am not qualified for this role.",
            "I have no prior professional experience.", "No work experience.",
            "This claim is unverified.", "Experience not provided.", "I am not licensed.",
            "I don't have a degree.", "I do not have experience in sales.",
        ):
            with self.subTest(note=note):
                self.check(note, "")

    def test_adjacent_claims_and_private_paragraphs(self):
        for note in ("Did not graduate.", "(No degree)", "[Not completed]", "I never graduated"):
            self.check(f"B.S. in Finance\n{note}\nCoursework in finance", "Coursework in finance")
        self.check("Reviewed shipments.\nPrivate note: gap\nSensitive follow up", "Reviewed shipments.\n")
        self.check("College coursework in finance (did  not graduate)", "College coursework in finance")
        self.check("No\u00a0degree", "")
        self.check("No management experience", "")
        self.check("Coursework in finance (not a degree)", "Coursework in finance")

    def test_does_not_silence_relevant_work(self):
        self.check("Prevented loss and investigated theft without interruption.",
                   "Prevented loss and investigated theft without interruption.")
        self.check("Delivered upgrades with no downtime.", "Delivered upgrades with no downtime.")
        self.check("Improved incident response by approximately 12% in six months.",
                   "Improved incident response by approximately 12% in six months.")
        self.check("High school diploma", "High school diploma")
        self.check("Reduced incomplete records by 17%.", "Reduced incomplete records by 17%.")
        self.check("Led internal review of incidents.", "Led internal review of incidents.")
        self.check("College coursework in tax accounting.", "College coursework in tax accounting.")

    def test_compounds_bullets_and_ranges(self):
        self.check(
            "- Multi-site commercial security operations, 2020–Present\r\n"
            "- Led start-, mid-, and end-of-shift briefings.\r\n"
            "- Introduced management-approved process improvements.\r\n"
            "- Improved fire-life safety and new-guard training.\r\n"
            "- Wrote access-control protocols for high-rises.\r\n"
            "- Excel (basic)\r\n",
            "• Commercial security operations across multiple sites, 2020 to Present\r\n"
            "• Led briefings at the start, midpoint and end of each shift.\r\n"
            "• Introduced process improvements approved by management.\r\n"
            "• Improved fire and life safety and training for new guards.\r\n"
            "• Wrote access control protocols for high rises.\r\n"
            "• Excel fundamentals\r\n",
        )
        for mark in "-‐‑‒–—―−﹘﹣－":
            with self.subTest(mark=mark):
                self.check(f"About $5,400{mark}$6,200", "About $5,400 to $6,200")
                self.check(f"May {mark} August 2023", "May to August 2023")
                self.check(f"2023{mark}2025", "2023 to 2025")
        self.check("2023-01-02 – 2023-04-23", "2023-01-02 to 2023-04-23")
        self.check("9 AM-5 PM", "9 AM to 5 PM")
        self.check("Net change was $-500.", "Net change was minus $500.")
        self.check("Results ranged from −7% to -3%.", "Results ranged from minus 7% to minus 3%.")
        self.check("Follow-up on fire‑safety and first‐aid.", "Follow up on fire safety and first aid.")
        self.check("Benefit\u00ads and training", "Benefits and training")

    def test_exact_text_keeps_spelling_and_symbols(self):
        name = "Example-Sample"
        contact = "A-B@example.invalid | +1-202-555-0100 | https://example.invalid/a-b"
        self.check(f"{name} | {contact}\nAZ-900 | Data-driven auditing",
                   f"{name} | {contact}\nAZ-900 | Data driven auditing", exact=(name,))
        self.check("Example-Sample — North-Lake", "Example-Sample, North-Lake", exact=(name, "North-Lake"))
        self.check("Example-Sample \ue000v0\ue001", "Example-Sample \ue000v0\ue001", exact=(name,))
        self.check("I did not graduate.", "", exact=("a", "I", "A"))

    def test_diagnostics_are_omitted_but_paragraphs_remain(self):
        self.check("Summary\nLed two teams.\nI lack formal training.\n\nSkills\nScheduling",
                   "Summary\nLed two teams.\n\nSkills\nScheduling")


if __name__ == "__main__":
    unittest.main()
