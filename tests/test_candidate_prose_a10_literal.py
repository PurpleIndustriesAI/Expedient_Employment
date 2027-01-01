"""Independent fictional source identity with multiline issuer metadata."""
import unittest
from job_pipeline.candidate_prose import credential_award_identities
from job_pipeline.tailoring import candidate_bullets
from tests.test_candidate_prose_a7_controls import fixture
from job_pipeline.matching import score_job
class Fresh(unittest.TestCase):
 def test_issuer_line_remains_part_of_qualified_award_with_ordinary_work(self):
  award='Certificate in Inspection';qualified=award+'\nIndependent Academy\nAnalyzed inspection data'
  keys=credential_award_identities(qualified)
  self.assertNotIn(award.lower(),keys)
  out=candidate_bullets([award,qualified],credentials={0:{'kind':'certificate','status':'pending','source_ref':'fixture'}})
  self.assertTrue(any('Independent Academy' in x for x in out))
 def test_semicolon_explicit_work_boundary_has_exact_award_identity(self):
  award='Certificate in Inspection';mixed=award+'; analyzed inspection data'
  self.assertIn(award.lower(),credential_award_identities(mixed))
 def test_distinct_ordinary_evidence_and_single_qualified_issuer_remain(self):
  j,p=fixture();m=score_job(j,p,'First Aid certificate')
  self.assertIn('First Aid certificate',m.matched_skills);self.assertIn('Analyzed inspection data',m.matched_evidence)
  self.assertNotIn('certificate in inspection',credential_award_identities('Certificate in Inspection\nIndependent Academy'))
if __name__=='__main__':unittest.main()
