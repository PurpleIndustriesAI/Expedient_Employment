"""Astra fictional role providers; no actual application or submission."""
import tempfile,unittest
from pathlib import Path
from expedient_swarm import *
J=digest(["fictional_job"]); P=digest(["fictional_profile"])
class Fake:
 provider_id="fixture_provider"
 def __init__(self,allowed=True,result=None):self.allowed=allowed;self.result=result;self.calls=[]
 def admit(self,w):return Admission(w.work_id,self.provider_id,w.mode,self.allowed)
 def execute(self,w,g):
  self.calls.append(w.role)
  return Receipt(w.work_id,self.provider_id,self.result or PREPARED[ROLES.index(w.role)],digest([w.work_id,"fictional evidence"]))
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/"fixture.db"
  self.c=Coordinator(self.path);self.addCleanup(self.c.close)
 def test_plan_default_order_and_scopes(self):
  x=plan(J,P);self.assertEqual(x,plan(J,P));self.assertEqual(tuple(w.role for w in x),ROLES);self.assertEqual(len({w.work_id for w in x}),5)
  self.assertNotIn("submit",MODES);self.assertNotIn("send",ROLES)
 def test_fictional_end_to_end_one_role_at_a_time(self):
  f=Fake();ports={r:f for r in ROLES}
  self.assertEqual([self.c.advance(J,P,ports) for _ in ROLES],list(PREPARED))
  self.assertEqual(self.c.advance(J,P,ports),"receipt_observed")
  self.assertEqual(f.calls,list(ROLES));self.assertTrue(all(s=="verified" for _,s in self.c.status(J,P)))
 def test_unavailable_never_executes(self):
  f=Fake();self.assertEqual(self.c.advance(J,P,{"application_draft":f}),"provider_unavailable");self.assertEqual(f.calls,[])
 def test_denied_and_restart_never_replay(self):
  f=Fake(False);self.assertEqual(self.c.advance(J,P,{"research":f}),"approval_held")
  second=Coordinator(self.path);self.addCleanup(second.close);self.assertEqual(second.advance(J,P,{"research":Fake()}),"reconcile_required");self.assertEqual(f.calls,[])
 def test_wrong_receipt_and_restart_held(self):
  f=Fake(result="draft_prepared");self.assertEqual(self.c.advance(J,P,{"research":f}),"reconcile_required")
  second=Coordinator(self.path);self.addCleanup(second.close);self.assertEqual(second.advance(J,P,{"research":f}),"reconcile_required");self.assertEqual(f.calls,["research"])
 def test_duplicate_profile_same_canonical_job(self):
  self.c.open(J,P)
  with self.assertRaises(Held):self.c.open(J,digest(["other_profile"]))
 def test_invalid_untyped_opaque_refs(self):
  for x in ("private/path",False,None,{"x":1}):
   with self.assertRaises(Held):plan(x,P)
 def test_partial_journal_loss_is_held(self):
  self.c.open(J,P);self.c.db.execute("DELETE FROM swarm_steps WHERE n=2")
  with self.assertRaises(Held):self.c.advance(J,P,{})
 def test_owner_binding_and_result_not_self_asserted(self):
  f=Fake();f.admit=lambda w:Admission("a"*64,f.provider_id,w.mode,True)
  self.assertEqual(self.c.advance(J,P,{"research":f}),"approval_held");self.assertEqual(f.calls,[])
 def test_claim_committed_before_provider_effect(self):
  f=Fake();c2=Coordinator(self.path);self.addCleanup(c2.close)
  def execute(w,g):
   self.assertEqual(c2.advance(J,P,{"research":f}),"reconcile_required")
   return Receipt(w.work_id,f.provider_id,PREPARED[0],"1"*64)
  f.execute=execute
  self.assertEqual(self.c.advance(J,P,{"research":f}),"source_verified")
