# A5 fictional compositional controls. Astra source worker; exact served model unavailable.
import unittest
from job_pipeline.candidate_prose import candidate_prose
from job_pipeline.tailoring import candidate_bullets
class A5(unittest.TestCase):
 def test_compositional_degree_qualifiers_and_separate_credentials(self):
  notes=['I do not hold any college degree','I haven’t received my bachelor’s degree','I never obtained my undergraduate degree','I was not awarded a degree','I did not earn my university degree','I do not possess a master’s degree']
  for note in notes:
   with self.subTest(note=note):
    for rows in (['Bachelor of Arts',note,'First Aid certificate','Coursework in finance'],[note,'First Aid certificate','Bachelor of Arts','Coursework in finance']):
     self.assertEqual(candidate_bullets(rows),['First Aid certificate','Coursework in finance'])
 def test_certificate_license_and_occupational_scope(self):
  for note in ['I am not certified','I have not been certified','I was not awarded a certificate','I do not hold any professional certificate']:
   self.assertEqual(candidate_bullets(['Certificate in Inspection',note,'Bachelor of Arts','Master Electrician']),['Bachelor of Arts','Master Electrician'])
  self.assertEqual(candidate_bullets(['Professional engineer license','I am not licensed','First Aid certificate']),['First Aid certificate'])
  self.assertEqual(candidate_bullets(['High school diploma','I did not obtain my college diploma']),['High school diploma'])
 def test_explicit_relationship_preserves_other_earned_award(self):
  rows=['I am not certified','First Aid certificate','Certificate in Inspection','Coursework in finance']
  self.assertEqual(candidate_bullets(rows,qualifies={0:2}),['First Aid certificate','Coursework in finance'])
 def test_inline_and_ordinary_work(self):
  self.assertEqual(candidate_prose('Coursework in finance (I did not receive my college degree)'),'Coursework in finance')
  self.assertEqual(candidate_prose('Bachelor of Arts (I do not have a degree)'),'')
  self.assertEqual(candidate_prose('Reduced incomplete records by 17%.\nMaster Electrician\nPortfolio: example-site.test/cv SY0-701 CVE-2025-12345'),'Reduced incomplete records by 17%.\nMaster Electrician\nPortfolio: example-site.test/cv SY0-701 CVE-2025-12345')
