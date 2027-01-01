# A3 fictional controls. Astra source worker; exact served model unavailable.
import unittest
from job_pipeline.candidate_prose import candidate_prose
from job_pipeline.tailoring import candidate_bullets
class A3(unittest.TestCase):
 def test_nonadjacent_and_possessive(self):
  self.assertEqual(candidate_prose('Bachelor of Arts\nCoursework in finance\nFirst Aid certificate\nI did not receive my degree').strip(),'Coursework in finance\nFirst Aid certificate')
  self.assertEqual(candidate_prose('Certificate in Inspection\nCertificate of completion not issued').strip(),'')
 def test_explicit_relationship_keeps_independent_award(self):
  rows=['Master of Science','Bachelor of Arts','Completed coursework in finance','I did not receive my degree']
  self.assertEqual(candidate_bullets(rows,qualifies={3:1}),['Master of Science','Completed coursework in finance'])
  self.assertEqual(candidate_bullets(rows),['Completed coursework in finance'])
 def test_invalid_relationship(self):
  rows=['First Aid certificate','Bachelor of Arts','No degree']
  for links in ({2:0},{2:2},{True:1},{2:4},{2:'1'}):
   with self.subTest(links=links),self.assertRaises(ValueError):candidate_bullets(rows,qualifies=links)
 def test_study_and_exact_identifiers(self):
  self.assertEqual(candidate_bullets(['Example College | College coursework in finance (no degree)','Bachelor of Arts','No degree']),['Example College | Coursework in finance'])
  self.assertIn('CVE-2025-12345',candidate_prose('CVE-2025-12345'))
