# A4 fictional controls. Astra source worker; exact served model unavailable.
import unittest
from job_pipeline.candidate_prose import candidate_prose
from job_pipeline.tailoring import candidate_bullets
class A4(unittest.TestCase):
 def test_generic_before_or_after_compatible_award(self):
  for source in ('Did not receive the credential\nCertificate in Inspection','Certificate in Inspection\nDid not receive the credential'):
   self.assertEqual(candidate_prose(source).strip(),'')
   self.assertEqual(candidate_bullets(source.splitlines()),[])
 def test_order_independent_scope_and_study(self):
  for rows in (['No degree','First Aid certificate','Bachelor of Arts','Completed coursework in finance'],['Bachelor of Arts','Completed coursework in finance','No degree','First Aid certificate']):
   self.assertEqual(set(candidate_bullets(rows)),{'First Aid certificate','Completed coursework in finance'})
 def test_explicit_generic_target_keeps_separately_earned_certificate(self):
  rows=['Did not receive the credential','First Aid certificate','Certificate in Inspection','Completed coursework in finance']
  self.assertEqual(candidate_bullets(rows,qualifies={0:2}),['First Aid certificate','Completed coursework in finance'])
 def test_bare_links_and_exact_ids(self):
  self.assertEqual(candidate_prose('Portfolio: example-site.test/cv?q=demo-file CVE-2025-12345 SY0-701'),'Portfolio: example-site.test/cv?q=demo-file CVE-2025-12345 SY0-701')
