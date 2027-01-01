// Model provenance: Astra 6.2. Fictional reference only, no live integration.
const DAY=86400000;
const SCHEMA="fictional_requirement_evidence_matrix.v1";
const EVIDENCE_STATES=["documented","self_reported","conflicting"];
const ORIGINS=["employment","volunteer","project","coursework","credential"];
const CONTEXTS=["production","practice","not_stated"];
const LEVELS=["required","preferred","practical"];
const FIXED_MAX_AGE_DAYS=7;
function deep(v){
  if(v&&typeof v==="object"&&!Object.isFrozen(v)){
    Object.values(v).forEach(deep);Object.freeze(v);
  }
  return v;
}
const ev=(id,fact,origin,context,status="documented")=>({id,fact,origin,context,status});
const rule=(id,fact,level,label,accepts,context=null)=>({id,fact,level,label,accepts,context});
const exact=(rules,evidence,practical={pay:null,level:null,location:null})=>({
  source_type:"fictional_exact_employer_posting",source_id:"FICTITIOUS_ROLE_A12",
  checked_on:"2026-12-21",rules,evidence,practical
});
const writing=rule("R01","evidence_notes","preferred","Employer example prefers evidence documentation.",["employment","volunteer","project","coursework"]);
const production=rule("R02","delivered_integration","required","Employer example explicitly requests a deployed production integration.",["employment","volunteer","project"],"production");
const credential=rule("R03","example_certificate","required","Employer example requests a specific documented fictional credential.",["credential"]);
const shift=rule("R04","shift_coverage","practical","Employer example states its schedule needs review.",[],null);
const ambiguous=rule("R05","delivered_integration","required","Employer example requires integration experience without defining accepted evidence.",null,null);
const unlabeled=rule("R06","delivered_integration","unclear","Employer example mentions integration experience without saying whether it is required or preferred.",null,null);
const paper=ev("E01","evidence_notes","coursework","practice");
const toy=ev("E02","delivered_integration","coursework","practice");
const practice=ev("E03","delivered_integration","project","practice");
const deployed=ev("E04","delivered_integration","project","production");
const work=ev("E05","delivered_integration","employment","production");
const talked=ev("E06","delivered_integration","volunteer","production","self_reported");
const conflict=ev("E07","delivered_integration","employment","production","conflicting");
const falseEquivalent=ev("E08","example_certificate","coursework","practice");
const knownCredential=ev("E09","example_certificate","credential","not_stated");
const unclearContext=ev("E10","delivered_integration","employment","not_stated");
const ITEMS=deep({
  notes:exact([writing],[paper]),
  context:exact([production],[toy,practice,unclearContext]),
  confirmed:exact([production],[toy,deployed]),
  confirmed_reversed:exact([production],[deployed,toy]),
  unsupported:exact([production],[paper]),
  corroboration:exact([production],[talked]),
  contradiction:exact([production],[work,conflict]),
  credentials:exact([credential],[falseEquivalent]),
  credential_present:exact([credential],[knownCredential]),
  unknown_rule:exact([ambiguous],[work]),
  unlabeled_level:exact([unlabeled],[work]),
  schedule:exact([shift],[],{pay:null,level:null,location:"Example City, United States"}),
  mixed:exact([writing,production,shift],[paper,deployed],{pay:null,level:null,location:"Example City, United States"}),
  discovery_only:{...exact([production],[work]),source_type:"fictional_secondary_role_pointer"},
  ambiguous_employer:{...exact([production],[work]),source_type:"fictional_employer_wording_conflict"}
});

function day(d){
  if(typeof d!=="string"||d.length!==10||!/^\d{4}-\d{2}-\d{2}(?![\s\S])/.test(d))return null;
  const n=Date.parse(d+"T00:00:00Z");
  return Number.isFinite(n)&&new Date(n).toISOString().slice(0,10)===d?n:null;
}
function out(rule,status,proof=[]){
  return {requirement_id:rule.id,employer_requirement_level:rule.level,employer_wording_fixture:rule.label,
    status,evidence:proof.map(x=>({id:x.id,origin:x.origin,context:x.context,status:x.status})).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0)};
}
function disposition(rule,evidence){
  if(rule.level==="unclear")return out(rule,"employer_requirement_level_hold");
  const same=evidence.filter(x=>x.fact===rule.fact);
  if(!LEVELS.includes(rule.level))return out(rule,"fixture_requirement_shape_hold");
  if(rule.level==="practical")return out(rule,"practical_constraint_review");
  if(!Array.isArray(rule.accepts))return out(rule,"employer_wording_needs_review",same);
  if(same.length===0)return out(rule,"requirement_not_yet_evidenced");
  if(same.some(x=>!EVIDENCE_STATES.includes(x.status)||!ORIGINS.includes(x.origin)||!CONTEXTS.includes(x.context)))
    return out(rule,"fixture_evidence_shape_hold");
  if(same.some(x=>x.status==="conflicting"))return out(rule,"evidence_conflict_hold",same);
  const doc=same.filter(x=>x.status==="documented");
  if(doc.length===0)return out(rule,"evidence_confirmation_needed",same);
  const accepted=doc.filter(x=>rule.accepts.includes(x.origin)&&(rule.context===null||rule.context===x.context));
  if(accepted.length)return out(rule,"supported_by_fixture_evidence",accepted);
  return out(rule,"transferable_or_incomplete_review",doc);
}
function held(reason,scope="not_assessed",seen=null){
  return deep({schema:SCHEMA,evidence_scope:"fictional_only",employer_evidence_state:scope,
    employer_fixture_source_id:seen,report_status:"hold",reason,requirements:[],
    practical:{pay:null,level:null,location:null},candidate_fit:"not_assessed",application_action:"none",ats_score:null});
}
// Exact selected fictional cases only. No candidate data, arbitrary records or real source allowed.
export function reviewRequirementEvidenceFixture(fixture,reportDate){
  const now=day(reportDate);
  if(typeof fixture!=="string"||!Object.hasOwn(ITEMS,fixture)||now===null)return held("FIXTURE_INPUT_NOT_SUPPORTED");
  const record=ITEMS[fixture];
  if(record.source_type!=="fictional_exact_employer_posting"){
    return held(record.source_type==="fictional_secondary_role_pointer"?"EXACT_EMPLOYER_POSTING_NEEDED":"EMPLOYER_WORDING_CONFLICT",
      record.source_type,null);
  }
  const seen=day(record.checked_on);
  if(seen===null||seen>now||(now-seen)/DAY>FIXED_MAX_AGE_DAYS)
    return held("EMPLOYER_SNAPSHOT_OUTSIDE_REVIEW_WINDOW",record.source_type,record.source_id);
  return deep({schema:SCHEMA,evidence_scope:"fictional_only",report_status:"separate_requirements",
    employer_evidence_state:record.source_type,employer_fixture_source_id:record.source_id,
    checked_on:record.checked_on,report_date:reportDate,
    requirements:record.rules.map(x=>disposition(x,record.evidence)), practical:{...record.practical},
    candidate_fit:"not_assessed",application_action:"none",ats_score:null});
}
