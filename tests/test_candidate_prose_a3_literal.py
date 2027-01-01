import unittest
from job_pipeline.candidate_prose import candidate_prose
from job_pipeline.tailoring import candidate_bullets
class Fresh(unittest.TestCase):
 def test_possessive_degree_caveat(self):
  s='Bachelor of Arts\nI did not receive my degree'
  self.assertNotIn('Bachelor of Arts',candidate_prose(s))
 def test_certificate_not_issued(self):
  self.assertNotIn('Certificate in Inspection',candidate_prose('Certificate in Inspection\nCertificate of completion not issued'))
 def test_separate_training_does_not_hide_later_award_caveat(self):
  a=candidate_bullets(['Bachelor of Arts','Completed coursework in finance','Did not graduate from Example College'])
  self.assertEqual(a,['Completed coursework in finance'])
 def test_independent_certificate_and_id(self):
  self.assertEqual(candidate_prose('First Aid certificate\nNo college degree was earned').strip(),'First Aid certificate')
  self.assertEqual(candidate_prose('CompTIA Security+ SY0-701'),'CompTIA Security+ SY0-701')
if __name__=='__main__':unittest.main()
