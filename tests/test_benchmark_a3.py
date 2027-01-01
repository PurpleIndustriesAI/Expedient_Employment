"""Astra A3 narrow independent receipt readback alias controls, fictional only."""
import unittest
from test_benchmark import fields,ref
from expedient_swarm.benchmark import make_event,unique_events,BenchmarkHeld
class A3(unittest.TestCase):
    def test_reconcile_own_alias_held_all_execution_lanes(self):
        for execution,layer,scope in (("live","native","private_operational"),("mock","fixture","fictional"),("source","source","fictional")):
            f=fields("receipt_reconcile",execution,layer,scope)
            with self.subTest(execution=execution),self.assertRaises(BenchmarkHeld):
                make_event(f|{"receipt_ref":f["evidence_ref"]})
    def test_prior_submission_as_evidence_valid_new_observation(self):
        a=make_event(fields("application_submit","live","native","private_operational"))
        r=make_event(fields("receipt_reconcile","live","native","private_operational")|
                     {"evidence_ref":a["receipt_ref"],"receipt_ref":ref("independent observation")})
        self.assertEqual(len(unique_events([r,a,r])),2)
        self.assertNotEqual(r["receipt_ref"],r["evidence_ref"])
    def test_other_receipt_read_semantics_preserved(self):
        f=fields("approval_check","live","native","private_operational")
        self.assertEqual(make_event(f|{"receipt_ref":f["evidence_ref"]})["outcome"],"pass")
if __name__=="__main__":unittest.main()
