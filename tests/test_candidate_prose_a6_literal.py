# Fictional controls, Astra independent source reviewer.
import unittest
from job_pipeline.tailoring import candidate_bullets
from job_pipeline.candidate_prose import candidate_prose
class Peer(unittest.TestCase):
 def test_pending_or_unissued_qualification(self):
  award='Certificate in Inspection'
  for note in ('Certification pending','I did not pass the certification exam','Certificate has not been issued'):
   with self.subTest(note=note):
    self.assertNotIn(award,candidate_bullets([award,note,'Coursework in finance']))
 def test_independent_coursework(self):
  self.assertEqual(candidate_bullets(['Coursework in finance','First Aid certificate']),['Coursework in finance','First Aid certificate'])
if __name__=='__main__':unittest.main()
