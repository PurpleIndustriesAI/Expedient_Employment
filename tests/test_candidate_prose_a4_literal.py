"""Independent fictional direct output controls. No applicant data."""
import unittest
from job_pipeline.candidate_prose import candidate_prose
from job_pipeline.tailoring import candidate_bullets
class Fresh(unittest.TestCase):
 def test_earlier_private_qualification_holds_later_award(self):
  text='First Aid certificate\nNo degree\nBachelor of Arts'
  self.assertNotIn('Bachelor of Arts',candidate_prose(text))
  self.assertIn('First Aid certificate',candidate_prose(text))
  self.assertEqual(candidate_bullets(text.splitlines()),['First Aid certificate'])
 def test_generic_credential_qualification_holds_award(self):
  self.assertNotIn('Certificate in Inspection',candidate_prose('Certificate in Inspection\nDid not receive the credential'))
 def test_bare_exact_link_survives_narrative(self):
  self.assertEqual(candidate_prose('Portfolio: example-site.test/cv'),'Portfolio: example-site.test/cv')
 def test_explicit_forward_link_keeps_independent_earned_award(self):
  rows=['I did not receive my degree','Master of Science','Bachelor of Arts','Completed coursework in finance']
  self.assertEqual(candidate_bullets(rows,qualifies={0:2}),['Master of Science','Completed coursework in finance'])
 def test_earned_certificate_coursework_and_exact_identifier(self):
  self.assertEqual(candidate_prose('Bachelor of Arts\nCoursework in finance\nFirst Aid certificate\nI did not receive my degree').strip(),'Coursework in finance\nFirst Aid certificate')
  self.assertEqual(candidate_prose('CompTIA Security+ SY0-701 and CVE-2025-12345'),'CompTIA Security+ SY0-701 and CVE-2025-12345')
if __name__=='__main__':unittest.main()
