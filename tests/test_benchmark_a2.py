"""Astra A2 fictional model, receipt and canonical discovery custody controls."""
import unittest
import test_benchmark as base
from expedient_swarm.benchmark import *
f=base.fields
ref=base.ref
class A2(unittest.TestCase):
    def test_exact_model_tool_groups(self):
        a=make_event(f()|dict(model="verified_ref",model_ref=ref("model a"),tool_ref=ref("tool a")))
        b=make_event(f(attempt=2)|dict(model="verified_ref",model_ref=ref("model b"),tool_ref=ref("tool a")))
        c=make_event(f(attempt=3)|dict(model="verified_ref",model_ref=ref("model a"),tool_ref=ref("tool b")))
        d=make_event(f(attempt=4)|dict(model="verified_ref",model_ref=ref("model a"),tool_ref=ref("tool a")))
        result=summarize([a,b,c,d,a])
        self.assertEqual(len(result),3)
        self.assertEqual(sorted(x["count"] for x in result),[1,1,2])
        self.assertEqual(len({x["model_group"] for x in result}),2)
        self.assertEqual(len({x["tool_group"] for x in result}),2)
        self.assertFalse(any("model_ref" in x or "tool_ref" in x for x in result))
    def test_cross_stage_receipt_and_auth_alias(self):
        a=make_event(f("approval_check"))
        b=make_event(f("receipt_reconcile",attempt=2)|dict(receipt_ref=a["receipt_ref"]))
        with self.assertRaises(BenchmarkHeld):unique_events([a,b])
        c=make_event(f("receipt_reconcile",attempt=2)|dict(receipt_ref=a["authorization_ref"],authorization_ref=ref("other grant")))
        with self.assertRaises(BenchmarkHeld):unique_events([a,c])
        self.assertEqual(len(unique_events([a,a])),1)
    def test_distinct_live_submission_grant_reuse(self):
        a=make_event(f("application_submit","live","native","private_operational"))
        b=make_event(f("application_submit","live","native","private_operational",2)|dict(receipt_ref=ref("new receipt")))
        with self.assertRaises(BenchmarkHeld):summarize([a,b])
        c=make_event(f("application_submit","live","native","private_operational",2)|dict(receipt_ref=ref("new receipt"),authorization_ref=ref("new exact grant")))
        self.assertEqual(sum(x["count"] for x in summarize([a,c,a])),2)
        unknown=make_event(f("application_submit","live","native","private_operational",3)|dict(outcome="unknown",observed="effect_unknown",failure="delivery_uncertain",receipt_ref=None))
        with self.assertRaises(BenchmarkHeld):summarize([a,unknown])
    def test_approval_effect_alias(self):
        for field in ("evidence_ref","receipt_ref"):
            x=f("application_submit","live","native","private_operational")
            with self.assertRaises(BenchmarkHeld):make_event(x|{field:x["authorization_ref"]})
    def fixture(self):
        run=ref("fictional discovery run")
        a,b,c=map(ref,("canonical A","canonical B","canonical C"))
        d1=make_event(f("discover","live","connector","public_technical")|dict(run_ref=run))
        d2=make_event(f("discover","live","connector","public_technical",2)|dict(run_ref=run))
        l1=make_event(f("duplicate_check","live","local","private_operational")|dict(run_ref=run,job_ref=a))
        l2=make_event(f("duplicate_check","live","local","private_operational")|dict(run_ref=run,job_ref=b))
        def obs(d,job,state,ledger=None,proof=None):
            return dict(discovery_event_id=d["event_id"],canonical_ref=job,observation_ref=ref(proof or ("proof "+job)),ledger_state=state,ledger_event_id=ledger["event_id"] if ledger else None)
        return run,(a,b,c),[d1,d2,l1,l2],obs
    def test_canonical_tally_dedup_unknown_separate(self):
        run,(a,b,c),events,obs=self.fixture();d1,d2,l1,l2=events
        rows=[obs(d1,a,"new",l1),obs(d2,a,"new",l1),obs(d1,b,"rediscovery",l2),obs(d1,c,"unknown")]
        expected=dict(distinct_canonical=3,net_new=1,rediscovery=1,unknown=1,classification_conflicts=0)
        self.assertEqual(discovery_tally(events,rows+rows,run),expected)
        self.assertEqual(discovery_tally(events[::-1],rows[::-1],run),expected)
        self.assertFalse(any("net_new" in x for x in summarize(events)))
    def test_conflicting_classification_unknown(self):
        run,(a,b,c),events,obs=self.fixture();d1,d2,l1,l2=events
        rows=[obs(d1,a,"new",l1),obs(d2,a,"rediscovery",l1)]
        self.assertEqual(discovery_tally(events,rows,run),dict(distinct_canonical=1,net_new=0,rediscovery=0,unknown=1,classification_conflicts=1))
    def test_unavailable_ledger_unknown_only(self):
        run,(a,b,c),events,obs=self.fixture();d1,d2,l1,l2=events
        result=discovery_tally(events[:2],[obs(d1,a,"unknown"),obs(d2,a,"unknown")],run)
        self.assertEqual(result["unknown"],1);self.assertEqual(result["net_new"],0)
        with self.assertRaises(BenchmarkHeld):discovery_tally(events[:2],[obs(d1,a,"new",l1)],run)
    def test_wrong_ledger_run_job_or_fixture(self):
        run,(a,b,c),events,obs=self.fixture();d1,d2,l1,l2=events
        for invalid in (obs(d1,a,"new",l2),obs(d1,a,"unknown",l1),obs(l1,a,"new",l1)):
            with self.assertRaises(BenchmarkHeld):discovery_tally(events,[invalid],run)
        wrong=make_event(f("duplicate_check","mock","fixture","fictional",2)|dict(run_ref=run,job_ref=a))
        with self.assertRaises(BenchmarkHeld):discovery_tally(events+[wrong],[obs(d1,a,"new",wrong)],run)
        with self.assertRaises(BenchmarkHeld):discovery_tally(events,[obs(d1,a,"new",l1)],ref("other run"))
    def test_observation_alias_and_shape(self):
        run,(a,b,c),events,obs=self.fixture();d1,d2,l1,l2=events
        with self.assertRaises(BenchmarkHeld):discovery_tally(events,[obs(d1,a,"new",l1,"same proof"),obs(d1,b,"rediscovery",l2,"same proof")],run)
        row=obs(d1,a,"new",l1)
        for changed in (dict(observation_ref=None),dict(canonical_ref="raw identifier"),dict(ledger_state="invented"),dict(note="private text")):
            with self.assertRaises(BenchmarkHeld):discovery_tally(events,[row|changed],run)
if __name__=="__main__":unittest.main()
