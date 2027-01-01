# A6 fictional structured source controls. Astra source worker, exact model unavailable.
import json, unittest
from pathlib import Path
from job_pipeline.candidate_prose import candidate_prose, credential_qualification, credential_claim_kinds
from job_pipeline.tailoring import candidate_bullets, build_tailoring_plan
from job_pipeline.matching import score_job
from job_pipeline.jobs import Job

def record(kind,status,source='fictional source reference'):
 return {'kind':kind,'status':status,'source_ref':source}
class A6(unittest.TestCase):
 def test_normalized_lifecycle_status(self):
  for note,status in [('Certification pending','pending'),('I did not pass the certification exam','failed'),('Certificate has not been issued','not_issued')]:
   self.assertEqual(credential_qualification(note),{'kind':'certificate','status':status})
   self.assertEqual(candidate_prose('Certificate in Inspection\n'+note+'\nCoursework in finance'),'Coursework in finance')
 def test_structured_source_states_and_unrecognized_private_note(self):
  rows=['Certificate in Inspection','Private information about this award','First Aid certificate','Coursework in finance','Bachelor of Arts']
  self.assertEqual(candidate_bullets(rows,qualifies={1:0},qualification_records={1:record('certificate','failed')},credentials={2:record('certificate','earned'),4:record('degree','pending')}),['First Aid certificate','Coursework in finance'])
  for state in ('pending','failed','not_issued','incomplete','unknown'):
   self.assertEqual(candidate_bullets(['Certificate in Inspection'],credentials={0:record('certificate',state)}),[])
 def test_typed_source_relationship_and_provenance(self):
  rows=['Certificate in Inspection','Private information about this award','Bachelor of Arts']
  for kwargs in ({'credentials':{0:record('degree','earned')}},{'credentials':{0:record('certificate','earned','')}},{'qualification_records':{1:record('certificate','failed')}},{'qualifies':{1:2},'qualification_records':{1:record('certificate','failed')}},{'qualifies':{1:0},'qualification_records':{1:record('certificate','earned')}}):
   with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):candidate_bullets(rows,**kwargs)
 def test_actual_profile_matching_preserves_relationship_before_filter(self):
  p=json.loads((Path(__file__).resolve().parents[1]/'job_pipeline/resources/sample_profile.json').read_text());c=p['candidate'];c['skills']=['recruiting coordination'];c['evidence']=[{'id':'award','skill':'recruiting coordination','evidence':'Certificate in Inspection','credential':record('certificate','earned')},{'id':'note','skill':'unrelated','evidence':'Private status only','qualification':record('certificate','not_issued'),'qualifiesEvidenceId':'award'},{'id':'aid','skill':'recruiting coordination','evidence':'First Aid certificate','credential':record('certificate','earned')},{'id':'work','skill':'recruiting coordination','evidence':'Coordinated recruitment'}]
  j=Job(id='fictional',url='https://example.test/job',title='Recruiting coordinator',company='Example',location='Remote',work_mode='remote',employment_type='full time',posted_date='',salary='',description='Recruiting coordination',required_skills=['recruiting coordination'])
  match=score_job(j,p);self.assertNotIn('Certificate in Inspection',match.matched_evidence);self.assertIn('First Aid certificate',match.matched_evidence);self.assertIn('Coordinated recruitment',match.matched_evidence);self.assertNotIn('Private status only',match.matched_evidence)
  plan=build_tailoring_plan(j,match);self.assertIn('First Aid certificate',plan['evidence_bullets']);self.assertNotIn('Certificate in Inspection',plan['evidence_bullets'])
  c['evidence'][2]['source']='different private source';self.assertRaisesRegex(ValueError,'source reference mismatch',score_job,j,p)
 def test_ordinary_work_and_inline_state(self):
  line='Managed certification records and software license inventory.';self.assertEqual(credential_claim_kinds(line),set());self.assertEqual(candidate_prose(line),line)
  self.assertEqual(candidate_prose('Certificate in Inspection (pending)'),'');self.assertEqual(candidate_prose('Coursework in finance (no degree)'),'Coursework in finance')
