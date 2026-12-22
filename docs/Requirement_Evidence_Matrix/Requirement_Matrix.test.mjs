// Model provenance: Astra 6.2. Deliberately fictional fixtures.
import test from "node:test";
import assert from "node:assert/strict";
import {reviewRequirementEvidenceFixture as review} from "./Requirement_Matrix.mjs";
const D="2026-12-22";
const run=id=>review(id,D);
const one=id=>run(id).requirements[0];
test("coursework can support a documentation preference when expressly accepted",()=>{
  const r=one("notes");assert.equal(r.employer_requirement_level,"preferred");
  assert.equal(r.status,"supported_by_fixture_evidence");assert.equal(r.evidence[0].origin,"coursework");
});
test("coursework, demo and unspecified workplace do not prove a production requirement",()=>{
  const a=one("context");assert.equal(a.employer_requirement_level,"required");
  assert.equal(a.status,"transferable_or_incomplete_review");
  assert.deepEqual(a.evidence.map(x=>x.context),["practice","practice","not_stated"]);
});
test("a documented production project can support evidence when explicitly accepted",()=>{
  const a=one("confirmed");assert.equal(a.status,"supported_by_fixture_evidence");
  assert.deepEqual(a.evidence.map(x=>x.origin),["project"]);
});
test("reversed evidence order produces the same deterministic decision",()=>assert.deepEqual(run("confirmed"),run("confirmed_reversed")));
test("an unrelated evidence type does not satisfy a requirement",()=>assert.equal(one("unsupported").status,"requirement_not_yet_evidenced"));
test("self-reported evidence is kept as such without making it verified",()=>{
  assert.equal(one("corroboration").status,"evidence_confirmation_needed");
  assert.equal(one("corroboration").evidence[0].status,"self_reported");
});
test("conflicting evidence is held even if another record appears sufficient",()=>assert.equal(one("contradiction").status,"evidence_conflict_hold"));
test("coursework cannot be relabeled as a credential",()=>{
  assert.equal(one("credentials").status,"transferable_or_incomplete_review");
  assert.equal(one("credentials").evidence[0].origin,"coursework");
});
test("specific fictional credential evidence can be retained as a credential",()=>{
  assert.equal(one("credential_present").status,"supported_by_fixture_evidence");
  assert.equal(one("credential_present").evidence[0].origin,"credential");
});
test("an explicit requirement is preserved when accepted evidence is unspecified",()=>{
  const r=one("unknown_rule");assert.equal(r.employer_requirement_level,"required");
  assert.match(r.employer_wording_fixture,/requires integration experience/);
  assert.equal(r.status,"employer_wording_needs_review");assert.deepEqual(r.evidence.map(x=>x.id),["E05"]);
});
test("a mention without priority is held as unclear rather than assumed required",()=>{
  const r=one("unlabeled_level");assert.equal(r.employer_requirement_level,"unclear");
  assert.match(r.employer_wording_fixture,/mentions integration experience without saying/);
  assert.equal(r.status,"employer_requirement_level_hold");assert.deepEqual(r.evidence,[]);
});
test("practical dimensions are not graded against candidate evidence",()=>{
  assert.equal(one("schedule").status,"practical_constraint_review");
  assert.deepEqual(run("schedule").practical,{pay:null,level:null,location:"Example City, United States"});
});
test("three evidence dimensions stay separate without overall judgment",()=>{
  const r=run("mixed");
  assert.deepEqual(r.requirements.map(x=>x.employer_requirement_level),["preferred","required","practical"]);
  assert.equal(r.candidate_fit,"not_assessed");assert.equal(r.ats_score,null);assert.equal(r.application_action,"none");
});
test("secondary posting hints do not become employer evidence",()=>{
  const r=run("discovery_only");assert.equal(r.reason,"EXACT_EMPLOYER_POSTING_NEEDED");assert.deepEqual(r.requirements,[]);
});
test("conflicting employer wording holds before any matching",()=>assert.equal(run("ambiguous_employer").reason,"EMPLOYER_WORDING_CONFLICT"));
test("future dated observer evidence is held",()=>assert.equal(review("mixed","2026-12-19").reason,"EMPLOYER_SNAPSHOT_OUTSIDE_REVIEW_WINDOW"));
test("explicit UTC seven-day fixture freshness limit",()=>{
  assert.equal(review("mixed","2026-12-28").report_status,"separate_requirements");
  assert.equal(review("mixed","2026-12-29").report_status,"hold");
});
test("malformed date and names yield nonreflective hold",()=>{
  for(const [id,d] of [["__proto__",D],["private.example.invalid",D],["mixed","2026-12-22\n"],["mixed","2026-02-29"],["mixed",null]]){
     const r=review(id,d);assert.equal(r.reason,"FIXTURE_INPUT_NOT_SUPPORTED");assert.deepEqual(r.requirements,[]);assert.ok(!JSON.stringify(r).includes("example.invalid"));
  }
});
test("caller objects are not coerced",()=>{
  let seen=0;const p={toString(){seen++;throw Error("not admitted");}};
  assert.equal(review(p,D).report_status,"hold");assert.equal(review("mixed",p).report_status,"hold");assert.equal(seen,0);
});
test("all outcomes preserve no live fit, ATS prediction, action or mutable evidence",()=>{
  for(const id of ["notes","context","confirmed","unsupported","corroboration","contradiction","credentials","credential_present","unknown_rule","unlabeled_level","schedule","mixed","discovery_only","ambiguous_employer"]){
   const a=run(id);assert.equal(a.candidate_fit,"not_assessed");assert.equal(a.ats_score,null);assert.equal(a.application_action,"none");
   assert.equal(a.evidence_scope,"fictional_only");assert.ok(Object.isFrozen(a.requirements));assert.ok(Object.isFrozen(a.practical));
  }
});
