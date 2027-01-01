"""Independent public prose fixture; fictional examples only."""
import unittest
from job_pipeline.candidate_prose import candidate_prose
from job_pipeline.tailoring import candidate_bullets
from job_pipeline.assistant import _document_reply
class Fresh(unittest.TestCase):
 def test_education_qualifier_extended_context(self):
  for award,note in [('Bachelor of Arts','Did not graduate from Example College'),('Master of Science','No degree was earned'),('Bachelor of Arts','Degree not awarded by Example College'),('B.S. in Finance','Did not graduate from college')]:
   with self.subTest(award=award,note=note):
    self.assertNotIn(award,candidate_prose(award+'\n'+note))
 def test_separate_evidence_records_do_not_promote_award(self):
  self.assertEqual(candidate_bullets(['Bachelor of Arts','Did not graduate from Example College']),[])
 def test_assistant_document_does_not_promote_award(self):
  self.assertNotIn('Bachelor of Arts',_document_reply('write resume','<candidate_document>Bachelor of Arts\nDid not graduate from Example College</candidate_document>'))
 def test_technical_identifiers_not_recast_as_ranges(self):
  for s in ['CVE-2025-12345','CompTIA Security+ SY0-701']:
   with self.subTest(s=s):self.assertEqual(candidate_prose(s),s)
 def test_supported_controls(self):
  self.assertEqual(candidate_prose('High school diploma'),'High school diploma')
  self.assertEqual(candidate_prose('Coursework in finance (no degree)'),'Coursework in finance')
  self.assertEqual(candidate_prose('CVE-2025-12345',exact=('CVE-2025-12345',)),'CVE-2025-12345')
if __name__=='__main__':unittest.main()
