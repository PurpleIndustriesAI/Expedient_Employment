"""Astra A4 fictional chronology controls, exact served model unavailable."""
import hashlib,json,tempfile,unittest
from pathlib import Path
from test_posting_formats_a2_controls import PacketCustody
from test_posting_formats import F,receipt

EARLIER='2026-12-31T22:59:00Z'
LATER='2026-12-31T23:01:00Z'
class Chronology(unittest.TestCase):
 def fixture(self,root):
  return PacketCustody().fixture(root)
 def test_equal_timestamp_distinct_receipts_and_earlier_exact_replay(self):
  with tempfile.TemporaryDirectory() as td:
   p,ctx,path,packet=self.fixture(Path(td));s=packet['resume_format']
   a={**receipt(s),'observed_at':EARLIER}
   b={**receipt(s,'6','7','accepted'),'observed_at':EARLIER}
   c={**receipt(s,'8','9','accepted'),'observed_at':LATER}
   current=F.reconcile_packet_receipt(F.reconcile_packet_receipt(F.reconcile_packet_receipt(packet,a),b),c)
   raw=json.dumps(current).encode();path.write_bytes(raw)
   self.assertEqual(F.reconcile_packet_receipt_file(path,a,expected_packet_sha256=hashlib.sha256(raw).hexdigest()),current)
   self.assertEqual(path.read_bytes(),raw)
 def test_reordered_stored_accepted_history_holds_draft_repreparation(self):
  with tempfile.TemporaryDirectory() as td:
   p,ctx,path,packet=self.fixture(Path(td));s=packet['resume_format']
   a={**receipt(s),'observed_at':LATER}
   b={**receipt(s,'6','7','accepted'),'observed_at':EARLIER}
   rows=F.reconcile_receipt(F.reconcile_receipt([],s,a),s,b)
   raw=json.dumps({**packet,'resume_format_receipts':rows}).encode();path.write_bytes(raw)
   with self.assertRaises(F.FormatError):
    F.write_prepared_packet(path,packet)
   self.assertEqual(path.read_bytes(),raw)
 def test_equal_timestamp_unknown_still_fences_later_attempt(self):
  with tempfile.TemporaryDirectory() as td:
   p,ctx,path,packet=self.fixture(Path(td));s=packet['resume_format']
   a={**receipt(s),'observed_at':EARLIER}
   b={**receipt(s,'6','7','unknown'),'observed_at':EARLIER}
   c={**receipt(s,'8','9','accepted'),'observed_at':EARLIER}
   current=F.reconcile_packet_receipt(F.reconcile_packet_receipt(packet,a),b)
   with self.assertRaises(F.FormatError):F.reconcile_packet_receipt(current,c)
   self.assertEqual(F.reconcile_packet_receipt(current,b),current)
if __name__=='__main__':unittest.main()
