"""Fictional packet custody tests. No real application or submission."""
from test_posting_formats import *
class Fresh(unittest.TestCase):
 def test_repeat_prepare_preserves_existing_receipt(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'sample.pdf';a=artifact('pdf');p.write_bytes(a['binding']['artifact']);ctx={'observations':[obs('accepted',['pdf'])],'artifacts':[a],'owner_choice':None}
   d=ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx);path=Path(d.packet_path);packet=json.loads(path.read_text());out=F.reconcile_packet_receipt(packet,receipt(packet['resume_format']));path.write_text(json.dumps(out));self.assertEqual(len(json.loads(path.read_text())['resume_format_receipts']),1)
   d2=ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx);self.assertEqual(Path(d2.packet_path),path);self.assertEqual(json.loads(path.read_text())['resume_format_receipts'],out['resume_format_receipts'])
 def test_packet_specific_ledger_rejects_foreign_prior_row(self):
  a=F.select(J,[obs('accepted',['pdf'])],[artifact('pdf')]);b=F.select(J2,[obs('accepted',['pdf'],J2)],[artifact('pdf',J2)]);foreign=F.reconcile_receipt([],b,receipt(b,'6','7'));p={'job':{'id':'job-a','url':'https://example.test/jobs/a'},'resume_format':a,'resume_format_receipts':foreign,'approval':'pending','external_submission_performed':False}
  with self.assertRaises(F.FormatError):F.reconcile_packet_receipt(p,receipt(a))
if __name__=='__main__':unittest.main()
