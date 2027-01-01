"""Astra independent fictional credential keyword custody."""
from pathlib import Path
import json, unittest
from job_pipeline.matching import score_job
from job_pipeline.tailoring import build_tailoring_plan
from job_pipeline.jobs import Job
class Fresh(unittest.TestCase):
 def test_pending_award_cannot_reenter_as_supported_skill_or_keyword(self):
  p=json.loads((Path(__file__).resolve().parents[1]/'job_pipeline/resources/sample_profile.json').read_text());c=p['candidate']
  c['skills']=['Certificate in Inspection'];c['summary']='Certificate in Inspection';c['evidence']=[{'id':'award','skill':'Certificate in Inspection','evidence':'Certificate in Inspection','credential':{'kind':'certificate','status':'pending','source_ref':'fictional'}}]
  j=Job(id='fictional',url='https://example.test/job',title='Inspector',company='Example',location='Remote',work_mode='remote',employment_type='full time',posted_date='',salary='',description='Certificate in Inspection',required_skills=['Certificate in Inspection'])
  match=score_job(j,p);self.assertNotIn('Certificate in Inspection',match.matched_evidence)
  self.assertNotIn('Certificate in Inspection',build_tailoring_plan(j,match)['priority_keywords_supported_by_resume'])
