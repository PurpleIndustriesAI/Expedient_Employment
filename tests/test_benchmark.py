"""Astra generic synthetic benchmark schema controls. No real job data."""
import unittest
import hashlib
from expedient_swarm.benchmark import *
def ref(label):return hashlib.sha256(label.encode()).hexdigest()
def fields(stage="research",execution="mock",layer="fixture",scope="fictional",attempt=1):
    expected,access,tools=STAGES[stage]
    return dict(schema=SCHEMA,job_ref=ref("fictional job"),run_ref=ref("fictional run"),stage=stage,
        attempt=attempt,agent="orion",model="unknown",model_ref=None,tool=tools[0],tool_ref=None,
        execution=execution,layer=layer,scope=scope,source_ref=ref("fictional source"),
        started_utc="2026-01-01T00:00:00.000000Z",ended_utc="2026-01-01T00:00:00.100000Z",
        elapsed_ns=100_000_000,call_count=1,expected=expected,observed=expected,outcome="pass",
        failure=None,access=access,authorization="verified",authorization_ref=ref("fictional grant"),
        evidence_ref=ref("fictional evidence"),receipt_ref=ref("fictional receipt") if access in ("owner_action","receipt_read") else None)
class Tests(unittest.TestCase):
    def test_all_stages(self):
        self.assertEqual(len(STAGES),17)
        for stage in STAGES:
            with self.subTest(stage=stage):self.assertEqual(make_event(fields(stage))["stage"],stage)
    def test_actual_mock_source_distinct(self):
        rows=[]
        for i,(ex,ly,sc) in enumerate((("mock","fixture","fictional"),("source","source","fictional"),("live","connector","public_technical"),("live","native","private_operational")),1):
            f=fields(execution=ex,layer=ly,scope=sc,attempt=i)
            rows.append(make_event(f))
        summary=summarize(rows)
        self.assertEqual(len(summary),4);self.assertEqual(sum(x["count"] for x in summary),4)
        self.assertFalse(any("job_ref" in x or "evidence_ref" in x for x in summary))
    def test_idempotent_dedup_order(self):
        a=make_event(fields());b=make_event(fields(attempt=2))
        self.assertEqual(unique_events([a,b,a]),unique_events([b,a]))
        self.assertEqual(sum(x["count"] for x in summarize([a,a,b])),2)
    def test_conflicting_attempt_same_identity(self):
        a=make_event(fields())
        for changed in (dict(elapsed_ns=2),dict(agent="qwen"),dict(execution="source",layer="source"),dict(outcome="held",observed="access_held",failure="access_unavailable")):
            b=make_event(fields()|changed)
            self.assertEqual(a["event_id"],b["event_id"])
            with self.assertRaises(BenchmarkHeld):unique_events([a,b])
    def test_invalid_primitives(self):
        for changed in (dict(elapsed_ns=True),dict(elapsed_ns=-1),dict(elapsed_ns=float("inf")),dict(attempt=False),dict(call_count=-1),dict(job_ref="private applicant text"),dict(tool="anything"),dict(stage="unregistered"),dict(started_utc="2026-02-30T00:00:00.000000Z"),dict(ended_utc="2025-01-01T00:00:00.000000Z"),dict(expected="not_run"),dict(access="owner_action"),dict(model_ref=ref("fake"))):
            with self.subTest(changed=changed),self.assertRaises(BenchmarkHeld):make_event(fields()|changed)
    def test_no_extra_or_subclass(self):
        class S(str):pass
        for changed in (dict(note="private applicant text"),dict(agent=S("orion")),dict(expected=S("source_verified")),dict(tool_ref=S(ref("tool")))):
            with self.assertRaises(BenchmarkHeld):make_event(fields()|changed)
    def test_pass_proof_outcome(self):
        for changed in (dict(evidence_ref=None),dict(failure="unknown"),dict(observed="not_run"),dict(authorization="held",authorization_ref=None)):
            with self.assertRaises(BenchmarkHeld):make_event(fields()|changed)
    def test_live_scope_and_call(self):
        for changed in (dict(execution="live"),dict(execution="mock",scope="private_operational"),dict(execution="live",layer="local",scope="public_technical",call_count=0)):
            with self.assertRaises(BenchmarkHeld):make_event(fields()|changed)
    def test_submission_scope_and_receipt(self):
        f=fields("application_submit","live","native","private_operational")
        self.assertEqual(make_event(f)["outcome"],"pass")
        for changed in (dict(scope="public_technical"),dict(authorization="not_required",authorization_ref=None),dict(receipt_ref=None),dict(receipt_ref=f["evidence_ref"]),dict(tool="provider_port")):
            with self.assertRaises(BenchmarkHeld):make_event(f|changed)
    def test_private_stage_requires_current_authorization(self):
        for stage in ("research","application_draft","ledger_update","approval_check"):
            f=fields(stage,"live","local","private_operational")
            with self.assertRaises(BenchmarkHeld):make_event(f|dict(authorization="not_required",authorization_ref=None))
    def test_fail_hold_unknown_skipped(self):
        for outcome,observed,failure,calls in (("fail","readback_failed","validation_failed",1),("held","provider_held","provider_unmounted",0),("unknown","effect_unknown","delivery_uncertain",1),("skipped","not_run","duplicate",0)):
            f=fields()|dict(outcome=outcome,observed=observed,failure=failure,call_count=calls,receipt_ref=None)
            self.assertEqual(make_event(f)["outcome"],outcome)
        with self.assertRaises(BenchmarkHeld):make_event(fields()|dict(outcome="skipped",observed="not_run",failure="duplicate"))
        with self.assertRaises(BenchmarkHeld):make_event(fields()|dict(outcome="unknown",observed="not_run",failure="unknown"))
    def test_receipt_model(self):
        f=fields("receipt_reconcile")
        for changed in (dict(receipt_ref=None),dict(model="verified_ref"),dict(authorization_ref=None)):
            with self.assertRaises(BenchmarkHeld):make_event(f|changed)
        self.assertEqual(make_event(f|dict(model="verified_ref",model_ref=ref("fictional model")))["model"],"verified_ref")
    def test_event_id_tampering(self):
        r=make_event(fields())
        with self.assertRaises(BenchmarkHeld):validate(r|{"event_id":"0"*64})
    def test_tailoring_context_stage_gates(self):
        for stage in ("employer_context","adjacent_evidence","ats_validate","visual_validate","rank"):
            f=fields(stage)
            self.assertEqual(make_event(f)["stage"],stage)
            with self.assertRaises(BenchmarkHeld):make_event(f|dict(expected="source_verified"))
            with self.assertRaises(BenchmarkHeld):make_event(f|dict(evidence_ref=None))
        f=fields("adjacent_evidence","live","local","private_operational")
        with self.assertRaises(BenchmarkHeld):make_event(f|dict(authorization="unknown",authorization_ref=None))
    def test_actual_submission_hold_unknown(self):
        f=fields("application_submit","live","native","private_operational")
        r=make_event(f|dict(outcome="held",observed="authorization_held",failure="authorization_missing",
             authorization="held",authorization_ref=None,receipt_ref=None,evidence_ref=None,call_count=0))
        self.assertEqual(r["outcome"],"held")
        r=make_event(f|dict(outcome="unknown",observed="effect_unknown",failure="delivery_uncertain",receipt_ref=None))
        self.assertEqual(r["outcome"],"unknown")
if __name__=="__main__":unittest.main()
