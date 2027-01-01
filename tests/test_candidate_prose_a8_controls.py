# A8 fictional duplicate source status controls. Astra source worker.
import unittest
from tests.test_candidate_prose_a7_controls import fixture, row, record
from job_pipeline.matching import score_job
from job_pipeline.tailoring import candidate_bullets, build_tailoring_plan
from job_pipeline.candidate_prose import candidate_prose

class A8(unittest.TestCase):
 def test_pending_conflicts_across_order_case_spacing_and_typed_earned(self):
  j,p=fixture();award='Certificate in Inspection';c=p['candidate']
  for state in ('pending','failed','not_issued','incomplete','unknown'):
   p,junk=fixture()[1],None;c=p['candidate']
   c['evidence'][0]['credential']['status']=state
   c['evidence'].append(row('duplicate',' certificate  IN inspection. ','certificate','earned',award))
   for order in (c['evidence'][:],list(reversed(c['evidence']))):
    c['evidence']=order;m=score_job(j,p,award)
    self.assertNotIn(award,m.matched_skills);self.assertNotIn(award,build_tailoring_plan(j,m)['priority_keywords_supported_by_resume'])
    self.assertIn('First Aid certificate',m.matched_skills);self.assertIn('Analyzed inspection data',m.matched_evidence)
 def test_exact_link_qualification_holds_duplicate_not_distinct_issuer(self):
  values=['Certificate in Inspection','Private note on original','Certificate in Inspection.','Certificate in Inspection, Independent Academy','Coursework in inspection']
  out=candidate_bullets(values,qualifies={1:0},credentials={0:record('certificate','earned'),3:record('certificate','earned')},qualification_records={1:record('certificate','failed')})
  self.assertEqual(out,['Certificate in Inspection, Independent Academy','Coursework in inspection'])
 def test_inline_unresolved_cannot_be_reintroduced_by_legacy_duplicate(self):
  self.assertEqual(candidate_prose('Certificate in Inspection (pending)\nCertificate in Inspection\nFirst Aid certificate'),'First Aid certificate')
 def test_only_explicit_source_resolution_releases_exact_award(self):
  j,p=fixture();c=p['candidate'];award='Certificate in Inspection'
  c['evidence'].append(row('duplicate',award,'certificate','earned'))
  self.assertNotIn(award,score_job(j,p).matched_skills)
  # A reviewed correction replaces the active source status; another import alone never wins.
  c['evidence'][0]['credential']['status']='earned'
  self.assertIn(award,score_job(j,p).matched_skills)
