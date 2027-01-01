"""Fictional realistic issuer formatting and exact award identity."""
import unittest
from job_pipeline.candidate_prose import credential_award_identities,credential_claim_kinds
from job_pipeline.tailoring import candidate_bullets
class Fresh(unittest.TestCase):
 def test_qualified_issuer_with_standard_name_formats(self):
  award='Certificate in Inspection';work='Analyzed inspection data'
  for issuer in ('National Certification Board','National Certification Board (NCB)','National Board of Certification'):
   with self.subTest(issuer=issuer):
    q=award+'\n'+issuer+'\n'+work
    self.assertIn(issuer,candidate_bullets([award,q,work],credentials={0:{'kind':'certificate','status':'pending','source_ref':'fixture'}}))
    self.assertNotIn(award.lower(),credential_award_identities(q))
 def test_genuine_award_not_confused_with_issuer(self):
  self.assertEqual(credential_claim_kinds('National Board Certification'),{'certificate'})
if __name__=='__main__':unittest.main()
