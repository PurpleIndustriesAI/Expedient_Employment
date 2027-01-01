"""Astra fictional A2 independent receipt and correction graph controls."""
import unittest
from test_candidate_intake import ref,q,e,results,verify_profile_readback,IntakeHeld,SCOPE,CONTEXT,DAY
class A2(unittest.TestCase):
    def fork(self):
        a=e("age_18_or_over",False)
        b=e("age_18_or_over",True,proof_ref=ref("branch one"),corrects_ref=a["proof_ref"])
        c=e("age_18_or_over",True,proof_ref=ref("branch two"),corrects_ref=a["proof_ref"])
        return a,b,c
    def test_explicit_reconciliation_all_heads(self):
        a,b,c=self.fork()
        self.assertEqual(results([q("age_18_or_over")],[a,b,c])["fields"][0]["state"],"conflict")
        d=e("age_18_or_over",True,proof_ref=ref("owner merge"),reconciles_refs=[b["proof_ref"],c["proof_ref"]])
        out=results([q("age_18_or_over")],[d,c,a,b])
        self.assertEqual(out["fields"][0]["state"],"resolved")
        self.assertEqual(out["fields"][0]["proof_refs"],[d["proof_ref"]])
        self.assertEqual(out,results([q("age_18_or_over")],[a,b,c,d]))
    def test_partial_reconciliation_holds(self):
        a,b,c=self.fork()
        f=e("age_18_or_over",True,proof_ref=ref("third head"),corrects_ref=a["proof_ref"])
        d=e("age_18_or_over",True,proof_ref=ref("partial merge"),reconciles_refs=[b["proof_ref"],c["proof_ref"]])
        self.assertEqual(results([q("age_18_or_over")],[a,b,c,d,f])["fields"][0]["state"],"conflict")
    def test_independent_agreement_not_fork(self):
        a=e("contact_email",ref("pointer"),source="profile_verified")
        b=e("contact_email",a["value"],source="owner_confirmed",proof_ref=ref("independent proof"))
        self.assertEqual(results([q("contact_email")],[a,b])["fields"][0]["state"],"resolved")
    def test_invalid_reconciliation_shape_scope_and_cycle(self):
        a,b,c=self.fork()
        d=e("age_18_or_over",True,proof_ref=ref("merge"))
        for refs in ([b["proof_ref"]],[b["proof_ref"],b["proof_ref"]],[b["proof_ref"],ref("missing")],[b["proof_ref"],d["proof_ref"]],"wrong"):
            with self.subTest(refs=refs),self.assertRaises(IntakeHeld):results([q("age_18_or_over")],[a,b,c,d|{"reconciles_refs":refs}])
        wrong=e("contact_email",ref("pointer"))
        with self.assertRaises(IntakeHeld):results([q("age_18_or_over")],[a,b,c,wrong,d|{"reconciles_refs":[b["proof_ref"],wrong["proof_ref"]]}])
        cyc=a|{"corrects_ref":d["proof_ref"]}
        with self.assertRaises(IntakeHeld):results([q("age_18_or_over")],[cyc,b,c,d|{"reconciles_refs":[b["proof_ref"],c["proof_ref"]]}])
    def fixture(self):
        a=e("contact_email",ref("old pointer"),verified_date="2026-01-01")
        b=e("contact_email",ref("new pointer"),source="owner_confirmed",proof_ref=ref("new proof"),corrects_ref=a["proof_ref"])
        qq=q("contact_email")
        p=dict(scope_ref=SCOPE,session_ref=ref("fresh session"),receipt_ref=ref("profile receipt"),fresh_session=True,persisted=True)
        rr=dict(question_ref=qq["question_ref"],field=qq["field"],scope_ref=SCOPE,context_ref=CONTEXT,observed_answer=b["value"],receipt_ref=ref("field receipt"),session_ref=p["session_ref"])
        return a,b,qq,p,rr
    def test_receipt_alias_old_and_current_evidence(self):
        a,b,qq,p,rr=self.fixture()
        for evidence_ref in (a["proof_ref"],b["proof_ref"]):
            with self.assertRaises(IntakeHeld):verify_profile_readback([qq],[a,b],DAY,[rr|{"receipt_ref":evidence_ref}],p)
            with self.assertRaises(IntakeHeld):verify_profile_readback([qq],[a,b],DAY,[rr],p|{"receipt_ref":evidence_ref})
            with self.assertRaises(IntakeHeld):verify_profile_readback([qq],[a,b],DAY,[rr|{"session_ref":evidence_ref}],p|{"session_ref":evidence_ref})
        self.assertEqual(verify_profile_readback([qq],[a,b],DAY,[rr],p)["state"],"readback_verified")
    def test_decline_exact_distinct_option(self):
        qq=q("voluntary_veteran",False,options_ref=ref("option set"),decline_option_ref=ref("option choice"))
        p=e("voluntary_veteran","decline")
        self.assertEqual(results([qq],[p])["fields"][0]["state"],"optional_declined")
        with self.assertRaises(IntakeHeld):results([qq|{"decline_option_ref":qq["options_ref"]}],[p])
if __name__=="__main__":unittest.main()
