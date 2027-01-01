"""Astra fictional field intake and persistence controls; no applicant data."""
import hashlib,unittest
from expedient_swarm.candidate_intake import *
def ref(s):return hashlib.sha256(("fictional "+s).encode()).hexdigest()
SCOPE=ref("application");CONTEXT=ref("meaning");DAY="2026-01-15"
def q(field,required=True,**kw):
    return dict(question_ref=ref("question "+field),field=field,scope_ref=SCOPE,context_ref=CONTEXT,
                required=required,options_ref=None,decline_option_ref=None)|kw
def e(field,value,**kw):
    kind,sources,_,scope,_=FIELDS[field]
    return dict(field=field,scope_ref=None if scope=="profile" else SCOPE,context_ref=None if scope=="profile" else CONTEXT,
        kind=kind,value=value,source=sources[-1],verified_date=DAY,proof_ref=ref("proof "+field),corrects_ref=None)|kw
def results(qs,es):
    return resolve(qs,es,DAY)
class Tests(unittest.TestCase):
    def test_full_field_catalog(self):
        self.assertGreaterEqual(len(FIELDS),35)
        for field in ("legal_first_name","legal_middle_name","legal_last_name","street_address","city","state_region","postal_code","primary_phone","alternate_phone","email_type","retention_consent","resume_attachment","work_authorized","age_18_or_over","education_level","voluntary_veteran"):
            self.assertIn(field,FIELDS)
    def test_resume_and_profile_evidence(self):
        data=[q("contact_email"),q("education_level"),q("experience_years"),q("resume_attachment")]
        er=[e("contact_email",ref("vault pointer")),e("education_level","high_school"),e("experience_years",5),e("resume_attachment",ref("packet"))]
        out=results(data,er);self.assertEqual(len(out["questions_required"]),0)
        self.assertTrue(all(row["state"]=="resolved" for row in out["fields"]))
    def test_repeat_question_single_required_batch(self):
        a=q("work_authorized")
        b=a|dict(question_ref=ref("same question alias"),required=False)
        out=results([a,b,a],[])
        self.assertEqual(len(out["questions_required"]),1)
        self.assertEqual(len(out["questions_required"][0]["question_refs"]),2)
    def test_global_question_grouped_across_applications(self):
        a=q("contact_email")
        b=a|dict(question_ref=ref("other application question"),scope_ref=ref("another application"))
        out=results([a,b],[])
        self.assertEqual(len(out["questions_required"]),1)
        self.assertEqual(len(out["questions_required"][0]["scope_refs"]),2)
        a=q("travel_acceptance");b=a|dict(question_ref=ref("other travel question"),scope_ref=ref("another application"))
        self.assertEqual(len(results([a,b],[])["questions_required"]),2)
    def test_verified_packet_correction(self):
        a=e("resume_attachment",ref("prior approved packet"))
        b=e("resume_attachment",ref("new separately verified packet"),proof_ref=ref("new packet proof"),corrects_ref=a["proof_ref"])
        self.assertEqual(results([q("resume_attachment")],[a,b])["fields"][0]["answer"],b["value"])
    def test_conflicting_question_identity(self):
        a=q("work_authorized")
        with self.assertRaises(IntakeHeld):results([a,a|dict(field="requires_sponsorship")],[])
    def test_option_conflict_one_batch(self):
        a=q("travel_acceptance");b=a|dict(question_ref=ref("alias"),options_ref=ref("other option set"))
        out=results([a,b],[e("travel_acceptance",True)])
        self.assertEqual(out["fields"][0]["state"],"conflict")
        self.assertEqual(len(out["questions_required"]),1)
    def test_verified_correction_supersedes(self):
        a=e("contact_email",ref("old pointer"),source="profile_verified",verified_date="2026-01-01")
        b=e("contact_email",ref("new pointer"),source="owner_confirmed",proof_ref=ref("new proof"),corrects_ref=a["proof_ref"])
        out=results([q("contact_email")],[a,b]);self.assertEqual(out["fields"][0]["answer"],b["value"])
        self.assertEqual(out["fields"][0]["proof_refs"],[b["proof_ref"]])
    def test_unlinked_conflict_no_latest_guess(self):
        a=e("contact_email",ref("old pointer"),verified_date="2026-01-01")
        b=e("contact_email",ref("new pointer"),proof_ref=ref("new proof"))
        self.assertEqual(results([q("contact_email")],[a,b])["fields"][0]["state"],"conflict")
    def test_correction_fork_conflict(self):
        a=e("age_18_or_over",False)
        b=e("age_18_or_over",True,proof_ref=ref("B"),corrects_ref=a["proof_ref"])
        c=e("age_18_or_over",False,proof_ref=ref("C"),corrects_ref=a["proof_ref"])
        self.assertEqual(results([q("age_18_or_over")],[a,b,c])["fields"][0]["state"],"conflict")
    def test_stale_evidence_and_no_fallback(self):
        a=e("travel_acceptance",True,verified_date="2025-11-01")
        b=e("travel_acceptance",False,proof_ref=ref("latest"),corrects_ref=a["proof_ref"],verified_date="2025-12-01")
        out=results([q("travel_acceptance")],[a,b])
        self.assertEqual(out["fields"][0]["state"],"stale")
        self.assertIsNone(out["fields"][0]["answer"])
    def test_application_scope_meaning(self):
        a=e("requires_sponsorship",False,context_ref=ref("other jurisdiction"))
        out=results([q("requires_sponsorship")],[a])
        self.assertEqual(out["fields"][0]["state"],"scope_mismatch")
        self.assertEqual(len(out["questions_required"]),1)
    def test_owner_attestation_not_resume(self):
        for field in ("work_authorized","age_18_or_over","requires_sponsorship","travel_acceptance","physical_duties_acceptance","retention_consent"):
            with self.subTest(field=field),self.assertRaises(IntakeHeld):results([q(field)],[e(field,True,source="resume_verified")])
    def test_voluntary_decline_only_actual_allowed(self):
        a=q("voluntary_gender",False,options_ref=ref("portal options"),decline_option_ref=ref("decline option"))
        p=e("voluntary_gender","decline")
        self.assertEqual(results([a],[p])["fields"][0]["answer"],a["decline_option_ref"])
        self.assertEqual(results([a|dict(decline_option_ref=None)],[p])["fields"][0]["state"],"optional_unanswered")
        self.assertEqual(results([a],[])["fields"][0]["state"],"optional_unanswered")
        self.assertEqual(results([a],[p|dict(value="owner_handoff")])["fields"][0]["state"],"optional_unanswered")
        self.assertEqual(results([a|dict(required=True,decline_option_ref=None)],[p])["questions_required"][0]["field"],"voluntary_gender")
        with self.assertRaises(IntakeHeld):results([a],[p|dict(value="inferred trait")])
    def test_invalid_types_and_provenance(self):
        for changed in (dict(value=True),dict(value=-1),dict(verified_date="2026-02-01"),dict(proof_ref="raw"),dict(scope_ref=None),dict(context_ref=None)):
            with self.subTest(changed=changed),self.assertRaises(IntakeHeld):results([q("experience_years")],[e("experience_years",2)|changed])
        with self.assertRaises(IntakeHeld):results([q("work_authorized")|dict(required=1)],[])
        with self.assertRaises(IntakeHeld):results([q("travel_acceptance")],[e("travel_acceptance",True,corrects_ref=ref("missing"))])
    def test_profile_readback_actual_state(self):
        qs=[q("contact_email"),q("education_level")];es=[e("contact_email",ref("pointer")),e("education_level","high_school")]
        profile=dict(scope_ref=SCOPE,session_ref=ref("fresh session"),receipt_ref=ref("profile readback"),fresh_session=True,persisted=True)
        rows=[dict(question_ref=x["question_ref"],field=x["field"],scope_ref=SCOPE,context_ref=CONTEXT,observed_answer=y["value"],receipt_ref=ref("readback "+x["field"]),session_ref=profile["session_ref"]) for x,y in zip(qs,es)]
        self.assertEqual(verify_profile_readback(qs,es,DAY,rows,profile)["state"],"readback_verified")
        self.assertEqual(verify_profile_readback(qs,es,DAY,rows[:1],profile)["reason"],"field_readback_incomplete")
        self.assertEqual(verify_profile_readback(qs,es,DAY,rows,profile|dict(persisted=False))["reason"],"profile_persistence_unverified")
        self.assertEqual(verify_profile_readback(qs,es,DAY,rows,profile|dict(fresh_session=False))["reason"],"profile_persistence_unverified")
        self.assertEqual(verify_profile_readback(qs,es,DAY,[rows[0]|dict(observed_answer=ref("wrong")),rows[1]],profile)["reason"],"field_value_mismatch")
        with self.assertRaises(IntakeHeld):verify_profile_readback(qs,es,DAY,[rows[0],rows[1]|dict(receipt_ref=rows[0]["receipt_ref"])],profile)
        self.assertEqual(verify_profile_readback(qs,es[:1],DAY,rows,profile)["reason"],"required_fields_unresolved")
if __name__=="__main__":unittest.main()
