# A9 fictional exact work boundary and issuer controls. Astra source worker.
import unittest
from tests.test_candidate_prose_a7_controls import fixture
from job_pipeline.candidate_prose import credential_award_identities
from job_pipeline.matching import score_job
from job_pipeline.tailoring import candidate_bullets

class A9(unittest.TestCase):
 def test_work_before_and_after_award_with_explicit_boundary(self):
  award='Certificate in Inspection';j,p=fixture()
  for mixed in ('Analyzed inspection data and '+award,award+' and analyzed inspection data',award+'\r\nAnalyzed inspection data','Analyzed inspection data\n'+award):
   self.assertIn(award.lower(),credential_award_identities(mixed))
   c=p['candidate'];c['evidence']=c['evidence'][:3]+[{'id':'mixed','skill':award,'evidence':mixed}]
   matched=score_job(j,p,mixed)
   self.assertNotIn(award,matched.matched_skills);self.assertIn('First Aid certificate',matched.matched_skills);self.assertIn('Analyzed inspection data',matched.matched_evidence)
 def test_preserve_explicit_issuer_comma_and_subject_conjunction(self):
  for text,expected,not_equivalent in [
   ('Certificate in Inspection, Independent Academy and analyzed data','certificate in inspection, independent academy','certificate in inspection'),
   ('Bachelor of Arts and Science and analyzed data','bachelor of arts and science','bachelor of arts'),
   ('Bachelor of Arts & Science and analyzed data','bachelor of arts & science','bachelor of arts'),
   ('Certificate in Inspection, Independent Academy','certificate in inspection, independent academy','certificate in inspection'),
   ('Certificate in Inspection\nIndependent Academy','certificate in inspection independent academy','certificate in inspection')]:
   keys=credential_award_identities(text);self.assertIn(expected,keys);self.assertNotIn(not_equivalent,keys)
 def test_mixed_source_only_held_when_exact_award_is_unresolved(self):
  work='Analyzed inspection data';award='Certificate in Inspection';typed={0:{'kind':'certificate','status':'pending','source_ref':'fixture'}}
  values=[award,award+' and '+work,award+', Independent Academy and '+work,work]
  out=candidate_bullets(values,credentials=typed)
  self.assertIn(award+', Independent Academy and '+work,out);self.assertIn(work,out)
  self.assertNotIn(award+' and '+work,out)
