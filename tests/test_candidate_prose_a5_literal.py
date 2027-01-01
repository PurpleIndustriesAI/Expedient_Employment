"""Independent fictional A4 claim accuracy controls; no personal resume data."""
import unittest
from job_pipeline.candidate_prose import candidate_prose
from job_pipeline.tailoring import candidate_bullets
PAIRS=[('Bachelor of Arts','I do not have a degree'),('Bachelor of Arts','Did not earn a bachelor’s degree'),('Certificate in Inspection','I am not certified'),('Bachelor of Arts','I did not receive my college degree')]
class Fresh(unittest.TestCase):
 def test_private_qualification_never_orphans_public_award(self):
  for award,note in PAIRS:
   with self.subTest(award=award,note=note):
    self.assertNotIn(award,candidate_prose(award+'\n'+note))
    self.assertNotIn(award,candidate_bullets([award,note]))
 def test_existing_explicit_controls(self):
  for note in ('I have no degree','No degree'):
   self.assertEqual(candidate_bullets(['Bachelor of Arts',note,'First Aid certificate']),['First Aid certificate'])
if __name__=='__main__':unittest.main()
