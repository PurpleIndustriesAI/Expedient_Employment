# A11 fictional issuer versus award structure. Astra source worker.
import unittest
from job_pipeline.candidate_prose import credential_claim_kinds,credential_claim_units,credential_award_identities,credential_record
from job_pipeline.tailoring import candidate_bullets
class A11(unittest.TestCase):
 def test_issuer_name_is_metadata_not_award_kind(self):
  for issuer in ('National Certification Board','State Licensure Commission','National Certification Board of Inspection'):
   self.assertEqual(credential_claim_kinds(issuer),set())
   self.assertEqual(credential_claim_kinds('Bachelor of Arts, '+issuer),{'degree'})
   self.assertEqual(credential_claim_units('Certificate in Inspection\n'+issuer),['Certificate in Inspection'])
 def test_genuine_named_or_compound_awards_remain_claims(self):
  for value in ('National Board Certification','First Aid certificate from National Certification Board','First Aid certification National Certification Board','Certification in Inspection'):
   self.assertEqual(credential_claim_kinds(value),{'certificate'})
  self.assertEqual(credential_claim_units('Certificate in Inspection\nFirst Aid certificate'),['Certificate in Inspection','First Aid certificate'])
  with self.assertRaises(ValueError):credential_record({'kind':'certificate','status':'earned','source_ref':'fixture'},'Certificate in Inspection\nFirst Aid certificate')
  self.assertEqual(credential_record({'kind':'certificate','status':'earned','source_ref':'fixture'},'Certificate in Inspection\nNational Certification Board')['status'],'earned')
 def test_exact_qualified_identity_held_independently_of_issuer_generic_word(self):
  award='Certificate in Inspection';qualified=award+'\nNational Certification Board';work='Analyzed inspection data'
  self.assertIn('certificate in inspection national certification board',credential_award_identities(qualified+'\n'+work))
  self.assertNotIn(award.lower(),credential_award_identities(qualified+'\n'+work))
  self.assertEqual(candidate_bullets([qualified,qualified+'\n'+work,award,work],credentials={0:{'kind':'certificate','status':'pending','source_ref':'fixture'}}),[award,work])
