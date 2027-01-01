"""A2 qualification and exact identifier controls; fictional narrative only. Astra source worker; exact model unavailable."""
import unittest
from job_pipeline.candidate_prose import candidate_prose
from job_pipeline.tailoring import candidate_bullets
class CandidateProseA2Controls(unittest.TestCase):
    def test_supported_study_and_separate_credentials(self):
        for source,expected in [
            ("Coursework in finance (Did not graduate from Example College)","Coursework in finance"),
            ("First Aid certificate\nNo degree was earned","First Aid certificate"),
            ("High school diploma\nDid not graduate from Example College","High school diploma"),
            ("Master Electrician\nNo degree was earned","Master Electrician"),
            ("Campus Security | Example University (site)\nNo degree was earned","Campus Security | Example University"),
        ]:
            with self.subTest(source=source):
                self.assertEqual(candidate_prose(source).strip(),expected)
    def test_unsupported_certification_and_private_qualification(self):
        for source in [
            "Certificate in Inspection\nDid not complete the program",
            "Certificate in Inspection\nDid not receive the certificate",
            "Certificate in Inspection\nNo certificate was awarded",
            "Bachelor of Arts\nPrivate note: Did not graduate from Example College",
            "Master of Science\nPrivate note:\nDegree not awarded by Example College",
            "Bachelor-of-Arts\nDid not graduate from Example College",
            "Bachelor of Arts\nThis degree was not completed",
            "Bachelor of Arts\nI have no degree",
        ]:
            with self.subTest(source=source):
                self.assertEqual(candidate_prose(source,exact=("Bachelor-of-Arts",)).strip(),"")
        self.assertEqual(candidate_bullets(["Bachelor of Arts","Private note: Did not graduate from Example College"]),[])
    def test_exact_ids_and_existing_clock_ranges(self):
        cases=[("CVE-2025-12345","CVE-2025-12345"),("SY0-701","SY0-701"),
               ("AZ-900","AZ-900"),("9 AM-5 PM","9 AM to 5 PM"),
               ("2023–2025","2023 to 2025"),("Net change was $-500.","Net change was minus $500.")]
        for s,e in cases:
            self.assertEqual(candidate_prose(s,exact=("CVE-2025-12345",)),e)
            self.assertEqual(candidate_prose(e,exact=("CVE-2025-12345",)),e)
    def test_remaining_positive_claim_preserved(self):
        self.assertEqual(candidate_prose("B.S. in Finance\nDid not graduate from college\nImproved security"),"Improved security")
if __name__=="__main__":unittest.main()
