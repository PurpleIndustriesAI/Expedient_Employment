"""Independent fictional packet chronology and generic ledger controls."""
from test_posting_formats_a2_controls import PacketCustody
from test_posting_formats import *
from dataclasses import replace

EARLIER='2026-12-31T22:59:00Z'
LATER='2026-12-31T23:01:00Z'
class Fresh(unittest.TestCase):
 def fixture(self,root):
  return PacketCustody().fixture(root)
 def test_backdated_unknown_cannot_append_after_later_accepted(self):
  with tempfile.TemporaryDirectory() as td:
   p,ctx,path,packet=self.fixture(Path(td));s=packet['resume_format']
   first={**receipt(s),'observed_at':LATER}
   old=F.reconcile_packet_receipt(packet,first);raw=json.dumps(old).encode();path.write_bytes(raw)
   second={**receipt(s,'6','7','unknown'),'observed_at':EARLIER}
   with self.assertRaises(F.FormatError):
    F.reconcile_packet_receipt_file(path,second,expected_packet_sha256=hashlib.sha256(raw).hexdigest())
   self.assertEqual(path.read_bytes(),raw)
 def test_reordered_historical_unknown_cannot_be_replayed(self):
  with tempfile.TemporaryDirectory() as td:
   p,ctx,path,packet=self.fixture(Path(td));s=packet['resume_format']
   first={**receipt(s),'observed_at':LATER}
   second={**receipt(s,'6','7','unknown'),'observed_at':EARLIER}
   rows=F.reconcile_receipt(F.reconcile_receipt([],s,first),s,second)
   raw=json.dumps({**packet,'resume_format_receipts':rows}).encode();path.write_bytes(raw)
   with self.assertRaises(F.FormatError):
    F.reconcile_packet_receipt_file(path,second,expected_packet_sha256=hashlib.sha256(raw).hexdigest())
   self.assertEqual(path.read_bytes(),raw)
 def test_monotonic_accepted_then_final_unknown_exact_replay(self):
  with tempfile.TemporaryDirectory() as td:
   p,ctx,path,packet=self.fixture(Path(td));s=packet['resume_format']
   first={**receipt(s),'observed_at':EARLIER};second={**receipt(s,'6','7','unknown'),'observed_at':LATER}
   current=F.reconcile_packet_receipt(F.reconcile_packet_receipt(packet,first),second)
   raw=json.dumps(current).encode();path.write_bytes(raw)
   self.assertEqual(F.reconcile_packet_receipt_file(path,second,expected_packet_sha256=hashlib.sha256(raw).hexdigest()),current)
   self.assertEqual(path.read_bytes(),raw)
 def test_generic_multi_requisition_not_packet_chronology(self):
  a=F.select(J,[obs('accepted',['pdf'])],[artifact('pdf')])
  b=F.select(J2,[obs('accepted',['pdf'],J2)],[artifact('pdf',J2)])
  one={**receipt(a),'observed_at':LATER}
  two={**receipt(b,'6','7','accepted'),'observed_at':EARLIER}
  out=F.reconcile_receipt(F.reconcile_receipt([],a,one),b,two)
  self.assertEqual([row['job_ref'] for row in out],[J,J2])
  self.assertTrue(all(row['submission_authority'] is False for row in out))
if __name__=='__main__':
 unittest.main()
