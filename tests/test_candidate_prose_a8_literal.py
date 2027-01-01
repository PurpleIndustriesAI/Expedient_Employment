"""Astra independent fictional duplicate award custody control."""
import unittest
from tests.test_candidate_prose_a7_controls import fixture
from job_pipeline.matching import score_job
from job_pipeline.tailoring import build_tailoring_plan
class Peer(unittest.TestCase):
 def test_pending_duplicate_legacy_cannot_reintroduce_award(self):
  j,p=fixture();award='Certificate in Inspection'
  p['candidate']['evidence'].append({'id':'legacy','skill':award,'evidence':award})
  m=score_job(j,p,award);plan=build_tailoring_plan(j,m)
  self.assertNotIn(award,m.matched_skills)
  self.assertNotIn(award,m.matched_evidence)
  self.assertNotIn(award,plan['priority_keywords_supported_by_resume'])
 def test_independent_earned_and_work_retained(self):
  j,p=fixture();m=score_job(j,p,'First Aid certificate')
  self.assertIn('First Aid certificate',m.matched_skills)
  self.assertIn('Analyzed inspection data',m.matched_evidence)
if __name__=='__main__':unittest.main()
