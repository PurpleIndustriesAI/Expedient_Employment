"""Synthetic document and transport fixtures only. No real applicant data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile
from job_pipeline.resume import extract_docx_text, resume_terms
from job_pipeline.integrations.resume_matcher import ResumeMatcherClient, ResumeMatcherError


class ResumeEvidenceTests(unittest.TestCase):
    def test_docx_keeps_word_breaks_and_repeated_paragraphs(self):
        body = '<w:p><w:r><w:t>Green</w:t><w:t>house</w:t><w:br/><w:t>ATS</w:t><w:cr/><w:t>Sample</w:t></w:r></w:p>'
        body += '<w:p><w:r><w:t>Sample</w:t></w:r></w:p>'
        with TemporaryDirectory() as folder:
            path = Path(folder) / "fixture.docx"
            with ZipFile(path, "w") as archive:
                archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + body + '</w:body></w:document>')
            self.assertEqual(extract_docx_text(path), "Greenhouse\nATS\nSample\nSample")

    def test_whole_terms_only(self):
        self.assertEqual(resume_terms("Bashby; LLMOps; preonboarding"), [])
        self.assertEqual(resume_terms("Ashby; LLM; onboarding."), ["Ashby ATS", "onboarding", "LLM"])

    def test_preview_requires_actual_scores(self):
        def preview(payload):
            return ResumeMatcherClient(transport=lambda *args: payload).preview("fixture", "job")
        for bad in [None, True, False, "NaN", "inf", -1, 101, {}, "incomplete"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ResumeMatcherError):
                    preview({"data": {"ats_score": {"overall_score": bad}}})
        for payload in [{"data": None}, {"data": {"ats_score": {}}},
                        {"data": {"ats_score": {"overall_score": 80, "sub_scores": {"skills": "nan"}}}}]:
            with self.subTest(payload=payload):
                with self.assertRaises(ResumeMatcherError):
                    preview(payload)
        for value in (0, "72.5", 100):
            self.assertEqual(preview({"data": {"ats_score": {"overall_score": value}}}).overall_score, float(value))
