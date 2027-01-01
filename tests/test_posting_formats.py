"""Fictional exact posting, format and application draft integration controls.
Astra source worker; exact served model unavailable. No external actions.
"""
import copy, hashlib, json, os, tempfile, unittest
from pathlib import Path
from job_pipeline import posting_formats as F, resume_versions as V
from job_pipeline.agents import ApplicationAgent, MatchAnalysis
from job_pipeline.jobs import Job
from job_pipeline.util import canonical_url

NOW='2026-12-31T23:00:00Z'
P='2'*64; R='3'*64
J=F.job_reference('job-a','https://example.test/jobs/a')
J2=F.job_reference('job-b','https://example.test/jobs/b')

def obs(state,formats,job=J,code='a',kind='posting'):
 return dict(job_ref=job,source_ref=hashlib.sha256(('source'+code).encode()).hexdigest(),evidence_sha256=hashlib.sha256(('evidence'+code).encode()).hexdigest(),source_kind=kind,state=state,formats=formats,observed_at=NOW)
def artifact(fmt,job=J,raw=None,profile=P):
 raw=raw if raw is not None else ('fictional artifact '+fmt).encode()
 args=dict(current_profile_ref=profile,artifact=raw,preview=b'fictional visual',format=fmt,source=b'fictional source',design=b'fictional design',source_format='json',renderer_ref=R)
 chain=V.append_version([],expected_tip=None,job_ref=job,profile_ref=args['current_profile_ref'],artifact=args['artifact'],preview=args['preview'],format=fmt,source=args['source'],design=args['design'],source_format=args['source_format'],renderer_ref=R)
 return {'chain':chain,'binding':{**args,'expected_tip':chain[-1]['version_ref']}}
def receipt(plan,attempt='4',code='5',state='accepted'):
 return dict(selection_ref=plan['selection_ref'],job_ref=plan['job_ref'],version_ref=plan['review_binding']['version_ref'],format=plan['chosen_format'],artifact_sha256=plan['review_binding']['artifact_sha256'],attempt_ref=attempt*64,receipt_ref=code*64,state=state,observed_at=NOW,receipt_kind='requisition_artifact')

def job(id='job-a',path='a'):
 return Job(id=id,url='https://example.test/jobs/'+path,title='Fictional role',company='Example employer',location='Example city',work_mode='onsite',employment_type='full time',posted_date=NOW,salary='',description='Fictional posting')
def match():
 return MatchAnalysis(score=90,fit_label='good',recommendation='apply',live_verified=True,direct_domain_verified=True,verification_url='https://example.test/jobs/a',verified_at=NOW,freshness={'fresh':True},matched_skills=[],matched_evidence=[],gaps=[],tailoring={},insights=[],blockers=[],discrepancies=[])
def profile():
 return {'contact':{'first_name':'Example','last_name':'Applicant','email':'applicant@example.test','phone':'2025550100','city':'Example','state':'OR','country':'US'},'eligibility':{'authorized_to_work_us':True,'requires_sponsorship':False}}

class PostingFormats(unittest.TestCase):
 def test_normalize_explicit_tokens(self):
  self.assertEqual(F.normalize_explicit_tokens(['.PDF','application/msword','.docx','text/html','link','form'])['formats'],['doc','docx','form','html','link','pdf'])
  for value in ([],['pdf','*/*'],['word'],['unknown']):self.assertEqual(F.normalize_explicit_tokens(value),{'state':'unknown','formats':[]})
 def test_unknown_never_defaults_to_available_pdf(self):
  for evidence in ([],[obs('unknown',[])]):
   r=F.select(J,evidence,[artifact('pdf')]);self.assertEqual(r['state'],'unknown');self.assertIsNone(r['chosen_format'])
 def test_single_requested_requires_exact_reviewed_artifact(self):
  r=F.select(J,[obs('requested',['doc'])],[artifact('pdf')]);self.assertEqual(r['state'],'held');self.assertEqual(r['chosen_format'],'doc');self.assertIsNone(r['review_binding'])
  r=F.select(J,[obs('requested',['doc'])],[artifact('doc')]);self.assertEqual(r['state'],'ready_for_review');self.assertFalse(r['submission_authority'])
 def test_accepted_choice_preference_and_unavailable_fallback(self):
  e=[obs('accepted',['pdf','docx']),obs('preferred',['pdf'],code='b')]
  self.assertEqual(F.select(J,e,[artifact('docx')])['reason'],'reviewed_artifact_unavailable')
  self.assertEqual(F.select(J,e,[artifact('docx')],owner_choice='docx')['chosen_format'],'docx')
  self.assertEqual(F.select(J,e,[artifact('html')],owner_choice='html')['reason'],'owner_choice_not_accepted')
  self.assertEqual(F.select(J,[e[0]],[artifact('docx')])['reason'],'owner_format_choice_required')
 def test_conflicting_sources_hold_without_fallback(self):
  for rows in ([obs('requested',['pdf']),obs('accepted',['docx'],code='b')],[obs('accepted',['pdf']),obs('accepted',['docx'],code='b')]):
   self.assertEqual(F.select(J,rows,[artifact('pdf')])['reason'],'conflicting_posting_evidence')
 def test_bad_observation_and_duplicate(self):
  for rows in ([obs('accepted',['pdf','pdf'])],[obs('unknown',['pdf'])],[obs('accepted',['pdf'],J2)],[obs('accepted',['pdf']),obs('accepted',['pdf'])],[{**obs('accepted',['pdf']),'observed_at':True}]):
   with self.subTest(rows=len(rows)),self.assertRaises(F.FormatError):F.select(J,rows,[])
 def test_review_exact_profile_source_and_format(self):
  a=artifact('docx');a['binding']['artifact']=b'changed'
  with self.assertRaises(F.FormatError):F.select(J,[obs('accepted',['docx'])],[a])
  with self.assertRaises(F.FormatError):F.select(J,[obs('accepted',['pdf'])],[artifact('pdf',J2)])
  with self.assertRaises(F.FormatError):F.select(J,[obs('accepted',['pdf','html'])],[artifact('pdf'),artifact('html',profile='6'*64)])
 def test_distinct_link_html_and_form(self):
  for fmt in ('html','link','form'):
   r=F.select(J,[obs('accepted',[fmt])],[artifact(fmt)]);self.assertEqual(r['chosen_format'],fmt);self.assertEqual(r['review_binding']['format'],fmt)
  self.assertEqual(F.select(J,[obs('requested',['link'])],[artifact('html')])['reason'],'reviewed_artifact_unavailable')
 def test_packet_file_readback_and_no_raw_bytes(self):
  a=artifact('pdf');ctx={'observations':[obs('accepted',['pdf'])],'artifacts':[a],'owner_choice':None}
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'sample.pdf';p.write_bytes(a['binding']['artifact'])
   d=ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx);packet=json.loads(Path(d.packet_path).read_text());r=packet['resume_format'];self.assertEqual(r['state'],'ready_for_review');self.assertEqual(packet['resume_format_receipts'],[]);self.assertFalse(packet['external_submission_performed']);self.assertEqual(packet['approval'],'pending')
   self.assertNotIn('fictional artifact',json.dumps(r));p.write_bytes(b'other file');d=ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx);packet=json.loads(Path(d.packet_path).read_text());self.assertIn('resume_format_confirmation',d.unresolved_questions);self.assertEqual(packet['resume_format']['state'],'held')
 def test_existing_manual_draft_and_explicit_online_payload(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'sample.pdf';p.write_bytes(b'fictional');d=ApplicationAgent().prepare(job(),match(),profile(),p,root);packet=json.loads(Path(d.packet_path).read_text());self.assertEqual(packet['resume_format']['state'],'unknown');self.assertTrue(packet['review_required'])
   ctx={'observations':[obs('requested',['form'])],'artifacts':[artifact('form')],'owner_choice':None};d=ApplicationAgent().prepare(job(),match(),profile(),None,root,format_context=ctx);self.assertNotIn('resume_file',d.unresolved_questions);self.assertFalse(json.loads(Path(d.packet_path).read_text())['external_submission_performed'])
 def test_nonregular_file_hold_without_opening(self):
  if not hasattr(os,'mkfifo'):self.skipTest('FIFO unavailable')
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'fixture.pdf';os.mkfifo(p)
   ctx={'observations':[obs('accepted',['pdf'])],'artifacts':[artifact('pdf')],'owner_choice':None}
   with self.assertRaises(F.FormatError):F.prepare_packet(J,ctx,p)
 def test_same_account_two_requisitions_no_default_receipt(self):
  a=F.select(J,[obs('accepted',['pdf'])],[artifact('pdf',raw=b'first fictional review')]);b=F.select(J2,[obs('accepted',['pdf'],J2)],[artifact('pdf',J2,raw=b'second fictional review')]);ra=receipt(a);rb=receipt(b,'6','7')
  existing=F.reconcile_receipt([],a,ra);self.assertEqual(F.reconcile_receipt(existing,a,ra),existing)
  for wrong in (ra,{**rb,'artifact_sha256':ra['artifact_sha256']},{**rb,'receipt_kind':'account_default'}):
   with self.assertRaises(F.FormatError):F.reconcile_receipt(existing,b,wrong)
  out=F.reconcile_receipt(existing,b,rb);self.assertEqual(len(out),2);self.assertTrue(all(x['submission_authority'] is False for x in out))
 def test_receipt_alias_wrong_format_and_uncertain_no_replay(self):
  a=F.select(J,[obs('accepted',['pdf'])],[artifact('pdf')]);r=receipt(a,state='unknown');existing=F.reconcile_receipt([],a,r)
  for wrong in ({**r,'state':'accepted'},{**r,'format':'html'},{**r,'receipt_ref':r['attempt_ref']},{**r,'attempt_ref':r['receipt_ref'],'receipt_ref':'8'*64}):
   with self.assertRaises(F.FormatError):F.reconcile_receipt(existing,a,wrong)
 def test_reconcile_actual_private_packet_without_submission_authority(self):
  a=F.select(J,[obs('accepted',['pdf'])],[artifact('pdf')]);p={'job':{'id':'job-a','url':'https://example.test/jobs/a'},'resume_format':a,'resume_format_receipts':[],'approval':'pending','external_submission_performed':False};before=copy.deepcopy(p)
  out=F.reconcile_packet_receipt(p,receipt(a));self.assertEqual(p,before);self.assertEqual(len(out['resume_format_receipts']),1);self.assertIs(out['external_submission_performed'],False);self.assertEqual(out['approval'],'pending')
  p['job']['url']='https://example.test/jobs/b';self.assertRaises(F.FormatError,F.reconcile_packet_receipt,p,receipt(a))
 def test_forged_noncanonical_selection_held(self):
  r=F.select(J,[obs('accepted',['pdf'])],[artifact('pdf')]);bad={**r,'allowed':['html'],'chosen_format':'html'};bad['selection_ref']=F.digest({k:v for k,v in bad.items() if k!='selection_ref'})
  with self.assertRaises(F.FormatError):F.reconcile_receipt([],bad,receipt(r))
 def test_hostile_mapping_key_and_primitive(self):
  class Alias(str):pass
  row=obs('accepted',['pdf']);row[Alias('state')]=row.pop('state')
  with self.assertRaises(F.FormatError):F.select(J,[row],[])
  with self.assertRaises(F.FormatError):F.select(J,[obs('accepted',['pdf'])],[],owner_choice=Alias('pdf'))
if __name__=='__main__':unittest.main()
