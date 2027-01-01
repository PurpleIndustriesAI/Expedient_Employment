"""Astra A3: fictional historical packet fence at all existing entry points."""
from test_posting_formats_a2_controls import PacketCustody
from test_posting_formats import *
class HistoricalFence(unittest.TestCase):
 def test_mixed_history_holds_all_packet_routes_but_generic_is_unchanged(self):
  case=PacketCustody()
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p,ctx,path,packet=case.fixture(root);s=packet['resume_format']
   first=receipt(s,state='unknown');second=receipt(s,'6','7',state='rejected')
   rows=F.reconcile_receipt([],s,first);rows=F.reconcile_receipt(rows,s,second)
   self.assertEqual(len(rows),2)
   old={**packet,'resume_format_receipts':rows};raw=json.dumps(old).encode();path.write_bytes(raw)
   for action in (
    lambda:F.reconcile_packet_receipt(old,first),
    lambda:F.reconcile_packet_receipt_file(path,first,expected_packet_sha256=hashlib.sha256(raw).hexdigest()),
    lambda:ApplicationAgent().prepare(job(),match(),profile(),p,root,format_context=ctx)):
    with self.assertRaisesRegex(F.FormatError,'uncertain prior packet receipt history'):action()
    self.assertEqual(path.read_bytes(),raw)
 def test_two_terminal_rows_without_uncertainty_remain_valid(self):
  case=PacketCustody()
  with tempfile.TemporaryDirectory() as td:
   p,ctx,path,packet=case.fixture(Path(td));s=packet['resume_format']
   first=receipt(s,state='rejected');second=receipt(s,'6','7',state='accepted')
   rows=F.reconcile_receipt([],s,first);rows=F.reconcile_receipt(rows,s,second)
   raw=json.dumps({**packet,'resume_format_receipts':rows}).encode();path.write_bytes(raw)
   self.assertEqual(F.reconcile_packet_receipt_file(path,second,expected_packet_sha256=hashlib.sha256(raw).hexdigest())['resume_format_receipts'],rows)
   self.assertEqual(path.read_bytes(),raw)
