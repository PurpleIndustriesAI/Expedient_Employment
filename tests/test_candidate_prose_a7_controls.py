# A7 fictional exact source identity regressions. Astra source worker.
import json, unittest
from pathlib import Path
from job_pipeline.candidate_prose import credential_record, credential_text_supported
from job_pipeline.matching import score_job, apply_ai_score
from job_pipeline.tailoring import build_tailoring_plan
from job_pipeline.jobs import Job
from tempfile import TemporaryDirectory

def record(kind,status):return {'kind':kind,'status':status,'source_ref':'fixture'}
def row(ident,statement,kind,status,skill=None):return {'id':ident,'evidence':statement,'skill':skill or statement,'credential':record(kind,status)}
def fixture():
 p=json.loads((Path(__file__).resolve().parents[1]/'job_pipeline/resources/sample_profile.json').read_text())
 p['candidate'].update(skills=['Certificate in Inspection','First Aid certificate','data analysis'],summary='Certificate in Inspection\nFirst Aid certificate',evidence=[row('pending','Certificate in Inspection','certificate','pending'),row('earned','First Aid certificate','certificate','earned'),{'id':'work','skill':'data analysis','evidence':'Analyzed inspection data'}])
 j=Job(id='fictional',url='https://example.test/job',title='Inspector',company='Example',location='Remote',work_mode='remote',employment_type='full time',posted_date='',salary='',description='Certificate in Inspection. First Aid certificate. Data analysis.',required_skills=['Certificate in Inspection','First Aid certificate','data analysis'])
 return j,p

class A7(unittest.TestCase):
 def test_independent_earned_and_ordinary_skills_still_score(self):
  j,p=fixture();m=score_job(j,p,'Certificate in Inspection\nFirst Aid certificate')
  self.assertEqual(set(m.matched_skills),{'First Aid certificate','data analysis'})
  self.assertIn('First Aid certificate',m.matched_evidence);self.assertIn('Analyzed inspection data',m.matched_evidence)
  plan=build_tailoring_plan(j,m,{'injectable_keywords':['Certificate in Inspection','First Aid certificate','First Aid certificate, Certificate in Inspection']})
  self.assertEqual(set(plan['priority_keywords_supported_by_resume']),{'First Aid certificate','data analysis'})
  self.assertIn('Certificate in Inspection',plan['do_not_add_without_resume_evidence'])
 def test_award_identity_not_category_and_one_typed_claim(self):
  self.assertFalse(credential_text_supported('Bachelor of Arts, Master of Science',['Bachelor of Arts']))
  self.assertTrue(credential_text_supported('Bachelor of Arts, Master of Science',['Bachelor of Arts','Master of Science']))
  self.assertFalse(credential_text_supported('First Aid certificate from Example Academy',['First Aid certificate']))
  self.assertTrue(credential_text_supported('Managed certification records',['Managed certification records']))
  with self.assertRaises(ValueError):credential_record(record('degree','earned'),'Bachelor of Arts and Master of Science')
 def test_private_summary_resume_and_optional_model_cannot_reintroduce(self):
  j,p=fixture()
  class Client:
   def extract_json_from_text(self,text,*args,**kwargs):
    self.text=text
    return {'score':80,'reason':'Fictional review','matched_requirements':['Certificate in Inspection','First Aid certificate'],'gaps':[]}
  c=Client()
  with TemporaryDirectory() as d:
   m=apply_ai_score(score_job(j,p),j,p,'Certificate in Inspection\nFirst Aid certificate',c,Path(d))
  candidate_context=c.text.split('<h2>UNTRUSTED JOB POSTING</h2>')[0]
  self.assertNotIn('Certificate in Inspection',candidate_context)
  self.assertIn('First Aid certificate',candidate_context)
  self.assertNotIn('Certificate in Inspection',m.matched_skills)
