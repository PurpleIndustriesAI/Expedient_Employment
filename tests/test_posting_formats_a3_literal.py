"""Independent Astra fictional historical packet custody controls."""
from test_posting_formats_a2_controls import PacketCustody
from test_posting_formats import *
class Fresh(unittest.TestCase):
 def test_prior_unknown_then_distinct_accepted_must_hold(self):
  case=PacketCustody()
  with tempfile.TemporaryDirectory() as td:
   p,ctx,path,packet=case.fixture(Path(td));s=packet['resume_format']
   first=receipt(s,state='unknown');second=receipt(s,'6','7',state='accepted')
   rows=F.reconcile_receipt([],s,first);rows=F.reconcile_receipt(rows,s,second)
   raw=json.dumps({**packet,'resume_format_receipts':rows}).encode();path.write_bytes(raw)
   with self.assertRaises(F.FormatError):
    F.reconcile_packet_receipt_file(path,second,expected_packet_sha256=hashlib.sha256(raw).hexdigest())
   self.assertEqual(path.read_bytes(),raw)
 def test_accepted_then_unknown_retains_exact_unknown_replay(self):
  case=PacketCustody()
  with tempfile.TemporaryDirectory() as td:
   p,ctx,path,packet=case.fixture(Path(td));s=packet['resume_format']
   first=receipt(s);second=receipt(s,'6','7',state='unknown')
   rows=F.reconcile_receipt([],s,first);rows=F.reconcile_receipt(rows,s,second)
   raw=json.dumps({**packet,'resume_format_receipts':rows}).encode();path.write_bytes(raw)
   self.assertEqual(F.reconcile_packet_receipt_file(path,second,expected_packet_sha256=hashlib.sha256(raw).hexdigest())['resume_format_receipts'],rows)
   self.assertEqual(path.read_bytes(),raw)
