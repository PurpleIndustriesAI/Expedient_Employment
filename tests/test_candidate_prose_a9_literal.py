"""Independent fictional mixed credential and ordinary work duplicate custody."""
import unittest
from tests.test_candidate_prose_a7_controls import fixture
from job_pipeline.matching import score_job
from job_pipeline.tailoring import build_tailoring_plan
from job_pipeline.candidate_prose import credential_award_identities
class Fresh(unittest.TestCase):
 def test_mixed_legacy_clause_does_not_reintroduce_pending_award(self):
  j,p=fixture();award='Certificate in Inspection';mixed=award+' and analyzed inspection data'
  p['candidate']['evidence'].append({'id':'mixed','skill':award,'evidence':mixed})
  m=score_job(j,p,mixed);plan=build_tailoring_plan(j,m)
  self.assertNotIn(award,m.matched_skills)
  self.assertFalse(any(award in item for item in m.matched_evidence))
  self.assertNotIn(award,plan['priority_keywords_supported_by_resume'])
 def test_multiline_legacy_claim_does_not_reintroduce_pending_award(self):
  j,p=fixture();award='Certificate in Inspection';mixed=award+'\nAnalyzed inspection data'
  p['candidate']['evidence'].append({'id':'mixed','skill':award,'evidence':mixed})
  m=score_job(j,p,mixed);self.assertNotIn(award,m.matched_skills)
  self.assertFalse(any(award in item for item in m.matched_evidence))
 def test_distinct_work_and_credential_remain(self):
  j,p=fixture();m=score_job(j,p,'First Aid certificate');self.assertIn('First Aid certificate',m.matched_skills);self.assertIn('Analyzed inspection data',m.matched_evidence)
if __name__=='__main__':unittest.main()
