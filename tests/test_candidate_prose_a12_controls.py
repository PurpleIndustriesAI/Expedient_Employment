# Astra A12 fictional exact institution and genuine award controls.
import unittest
from job_pipeline.candidate_prose import credential_claim_kinds,credential_award_identities,credential_record
class A12(unittest.TestCase):
 def test_exact_acronym_and_reverse_metadata(self):
  for issuer in ('National Certification Board (NCB)','National Board of Certification','National Board of Licensure (NBOL)'):
   self.assertEqual(credential_claim_kinds(issuer),set())
   q='Certificate in Inspection\n'+issuer+'\nAnalyzed work'
   self.assertIn('certificate in inspection '+issuer.lower(),credential_award_identities(q))
   self.assertEqual(credential_record({'kind':'certificate','status':'earned','source_ref':'fixture'},'Certificate in Inspection\n'+issuer)['status'],'earned')
 def test_genuine_and_ambiguous_awards_remain_claims(self):
  for text in ('National Board Certification','National Certification Board (PhD)','National Certification Board (XYZ)','Earned National Board Certification','First Aid certification from National Certification Board (NCB)'):
   self.assertIn('certificate',credential_claim_kinds(text))
