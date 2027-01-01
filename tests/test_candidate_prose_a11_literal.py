"""Fictional issuer metadata containing the word Certification."""
import unittest
from job_pipeline.candidate_prose import credential_award_identities
from job_pipeline.tailoring import candidate_bullets
class Fresh(unittest.TestCase):
 def test_issuer_word_does_not_create_unqualified_award_alias(self):
  award='Certificate in Inspection';issuer='National Certification Board';work='Analyzed inspection data'
  qualified=award+'\n'+issuer+'\n'+work
  keys=credential_award_identities(qualified)
  self.assertIn('certificate in inspection national certification board',keys)
  self.assertNotIn('certificate in inspection',keys)
 def test_distinct_issuer_retained_in_actual_bullets(self):
  award='Certificate in Inspection';work='Analyzed inspection data'
  for issuer in ('Independent Academy','National Certification Board'):
   with self.subTest(issuer=issuer):
    qualified=award+'\n'+issuer+'\n'+work
    out=candidate_bullets([award,qualified,work],credentials={0:{'kind':'certificate','status':'pending','source_ref':'fixture'}})
    self.assertIn(issuer,out);self.assertIn(work,out)
if __name__=='__main__':unittest.main()
