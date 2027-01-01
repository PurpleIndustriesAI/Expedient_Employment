# A10 fictional contiguous issuer and explicit work boundary controls. Astra source worker.
import unittest
from job_pipeline.candidate_prose import credential_award_identities
from job_pipeline.matching import score_job
from job_pipeline.tailoring import candidate_bullets
from tests.test_candidate_prose_a7_controls import fixture

class A10(unittest.TestCase):
 def test_contiguous_issuer_metadata_and_subject_stay_exact(self):
  for text,expected,unsupported in [
   ('Certificate in Inspection\nIndependent Academy\nDepartment of Engineering\nAnalyzed data','certificate in inspection independent academy department of engineering','certificate in inspection'),
   ('Certificate in Inspection; Independent Academy; analyzed data','certificate in inspection; independent academy','certificate in inspection'),
   ('Bachelor of Arts & Science\nIndependent Academy; analyzed data','bachelor of arts & science independent academy','bachelor of arts'),
   ('Analyzed data; Certificate in Inspection\nIndependent Academy','certificate in inspection independent academy','certificate in inspection')]:
   keys=credential_award_identities(text);self.assertIn(expected,keys);self.assertNotIn(unsupported,keys)
 def test_semicolon_both_directions_hold_exact_award_and_preserve_work(self):
  award='Certificate in Inspection';j,p=fixture();c=p['candidate']
  for mixed in (award+'; analyzed inspection data','Analyzed inspection data; '+award):
   c['evidence']=c['evidence'][:3]+[{'id':'mixed','skill':award,'evidence':mixed}]
   m=score_job(j,p,mixed);self.assertNotIn(award,m.matched_skills);self.assertIn('First Aid certificate',m.matched_skills);self.assertIn('Analyzed inspection data',m.matched_evidence)
 def test_qualified_award_with_contiguous_metadata_not_collapsed_to_generic(self):
  award='Certificate in Inspection';qualified=award+'\nIndependent Academy\nAnalyzed inspection data'
  out=candidate_bullets([award,qualified,'Analyzed inspection data'],credentials={0:{'kind':'certificate','status':'pending','source_ref':'fixture'}})
  self.assertIn('Independent Academy',out);self.assertIn('Analyzed inspection data',out)
