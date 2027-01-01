"""Fictional atomic packet custody controls. Astra source worker; exact model unavailable."""
from test_posting_formats import *
from unittest.mock import patch
class PacketCustody(unittest.TestCase):
 def fixture(self,root):
  a=artifact('pdf');p=root/'sample.pdf';p.write_bytes(a['binding']['artifact']);ctx={'observations':[obs('accepted',['pdf'])],'artifacts':[a],'owner_choice':None}
  d=ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx);path=Path(d.packet_path);packet=json.loads(path.read_text());return p,ctx,path,packet
 def record(self,path,packet,state='accepted'):
  return F.reconcile_packet_receipt_file(path,receipt(packet['resume_format'],state=state),expected_packet_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
 def test_exact_repeat_after_receipt_no_byte_rewrite(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p,ctx,path,packet=self.fixture(root);out=self.record(path,packet);raw=path.read_bytes()
   d=ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx);self.assertEqual(Path(d.packet_path),path);self.assertEqual(path.read_bytes(),raw);self.assertEqual(json.loads(raw)['resume_format_receipts'],out['resume_format_receipts'])
 def test_selection_or_candidate_drift_holds_exact_history(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p,ctx,path,packet=self.fixture(root);self.record(path,packet);raw=path.read_bytes();profile2=profile();profile2['contact']['city']='Other fictional city'
   with self.assertRaisesRegex(F.FormatError,'receipt packet changed'):ApplicationAgent().prepare(job(),match(),profile2,p,root,format_context=ctx)
   p.write_bytes(b'other');withheld={'observations':[obs('accepted',['docx'])],'artifacts':[artifact('docx',raw=b'other')],'owner_choice':None}
   with self.assertRaisesRegex(F.FormatError,'receipt selection changed'):ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=withheld)
   self.assertEqual(path.read_bytes(),raw)
 def test_unknown_prior_holds_without_replay(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p,ctx,path,packet=self.fixture(root);old=self.record(path,packet,'unknown');raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
   with self.assertRaisesRegex(F.FormatError,'uncertain prior'):ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx)
   with self.assertRaises(F.FormatError):F.reconcile_packet_receipt_file(path,receipt(packet['resume_format'],'6','7'),expected_packet_sha256=digest)
   self.assertEqual(F.reconcile_packet_receipt_file(path,receipt(packet['resume_format'],state='unknown'),expected_packet_sha256=digest),old);self.assertEqual(path.read_bytes(),raw)
 def test_packet_prior_wrong_requisition_or_artifact_held(self):
  a=F.select(J,[obs('accepted',['pdf'])],[artifact('pdf')]);b=F.select(J2,[obs('accepted',['pdf'],J2)],[artifact('pdf',J2)]);foreign=F.reconcile_receipt([],b,receipt(b,'6','7'));same=F.reconcile_receipt([],a,receipt(a));base={'job':{'id':'job-a','url':'https://example.test/jobs/a'},'resume_format':a,'approval':'pending','external_submission_performed':False}
  self.assertEqual(len(F.reconcile_receipt(foreign,a,receipt(a))),2)
  for rows in (foreign,[{**same[0],'artifact_sha256':'a'*64}],same+same):
   with self.assertRaises(F.FormatError):F.reconcile_packet_receipt({**base,'resume_format_receipts':rows},receipt(a))
 def test_invalid_prior_json_or_approval_does_not_overwrite(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p,ctx,path,packet=self.fixture(root)
   for raw in (b'{"job":1,"job":2}',json.dumps({**packet,'approval':'approved'}).encode(),json.dumps({**packet,'external_submission_performed':True}).encode(),json.dumps({**packet,'resume_format_receipts':None}).encode()):
    path.write_bytes(raw)
    with self.assertRaises(F.FormatError):ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx)
    self.assertEqual(path.read_bytes(),raw)
 def test_busy_lock_and_stale_witness_preserve_bytes(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p,ctx,path,packet=self.fixture(root);raw=path.read_bytes();lock=path.with_name('.'+path.name+'.format.lock');lock.write_bytes(b'fixture')
   with self.assertRaisesRegex(F.FormatError,'custody busy'):ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx)
   self.assertEqual(lock.read_bytes(),b'fixture');self.assertEqual(path.read_bytes(),raw);lock.unlink()
   with self.assertRaisesRegex(F.FormatError,'stale packet witness'):F.reconcile_packet_receipt_file(path,receipt(packet['resume_format']),expected_packet_sha256='0'*64)
   self.assertEqual(path.read_bytes(),raw)
 def test_replace_failure_preserves_original_and_no_temp(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p,ctx,path,packet=self.fixture(root);raw=path.read_bytes()
   with patch.object(F.os,'replace',side_effect=OSError('fictional fail')):
    with self.assertRaisesRegex(F.FormatError,'uncertain'):self.record(path,packet)
   self.assertEqual(path.read_bytes(),raw);self.assertFalse(list(root.glob('.*.tmp')));self.assertFalse(list(root.glob('.*.lock')))
 def test_noncooperative_change_before_replace_held(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p,ctx,path,packet=self.fixture(root);changed=b'{"fictional":"external change"}';real=F.os.fsync
   def drift(fd):real(fd);path.write_bytes(changed)
   with patch.object(F.os,'fsync',side_effect=drift):
    with self.assertRaisesRegex(F.FormatError,'changed before replace'):self.record(path,packet)
   self.assertEqual(path.read_bytes(),changed)
 def test_hardlink_packet_and_legacy_pending_scope(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p,ctx,path,packet=self.fixture(root);legacy={k:v for k,v in packet.items() if k not in ('resume_format','resume_format_receipts')};path.write_text(json.dumps(legacy));ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx);self.assertIn('resume_format',json.loads(path.read_text()))
   alias=root/'alias.json';os.link(path,alias);raw=path.read_bytes()
   with self.assertRaisesRegex(F.FormatError,'path or size'):self.record(path,packet)
   self.assertEqual(path.read_bytes(),raw);self.assertEqual(alias.read_bytes(),raw)
if __name__=='__main__':unittest.main()
