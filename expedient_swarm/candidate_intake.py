"""Astra source: deterministic candidate field intake, no portal or submission."""
from datetime import date
from collections import deque
import re

SCHEMA="candidate_field_intake_v1"
HEX=re.compile(r"[0-9a-f]{64}\Z")
DATE=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
OWNER=("owner_confirmed",)
PROFILE=("owner_confirmed","profile_verified")
DOC=("owner_confirmed","profile_verified","resume_verified")
# Field -> (value kind, allowable evidence sources, max age days, scope, voluntary)
FIELDS={
 "legal_first_name":("opaque",PROFILE,365,"profile",False),
 "legal_middle_name":("opaque",PROFILE,365,"profile",False),
 "legal_last_name":("opaque",PROFILE,365,"profile",False),
 "street_address":("opaque",PROFILE,90,"profile",False),
 "city":("opaque",PROFILE,90,"profile",False),
 "state_region":("opaque",PROFILE,90,"profile",False),
 "postal_code":("opaque",PROFILE,90,"profile",False),
 "primary_phone":("opaque",PROFILE,90,"profile",False),
 "primary_phone_type":("opaque",PROFILE,90,"profile",False),
 "alternate_phone":("opaque",PROFILE,90,"profile",False),
 "alternate_phone_type":("opaque",PROFILE,90,"profile",False),
 "email_type":("opaque",PROFILE,90,"profile",False),
 "retention_consent":("bool",OWNER,30,"application",False),
 "contact_name":("opaque",PROFILE,365,"profile",False),
 "contact_email":("opaque",PROFILE,90,"profile",False),
 "contact_phone":("opaque",PROFILE,90,"profile",False),
 "contact_location":("opaque",PROFILE,90,"profile",False),
 "professional_link":("opaque",PROFILE,180,"profile",False),
 "education_level":("education",DOC,365,"profile",False),
 "education_detail":("opaque",DOC,365,"profile",False),
 "work_authorized":("bool",OWNER,90,"application",False),
 "age_18_or_over":("bool",OWNER,365,"profile",False),
 "requires_sponsorship":("bool",OWNER,90,"application",False),
 "voluntary_gender":("decline",OWNER,365,"profile",True),
 "voluntary_race_ethnicity":("decline",OWNER,365,"profile",True),
 "voluntary_veteran":("decline",OWNER,365,"profile",True),
 "voluntary_disability":("decline",OWNER,365,"profile",True),
 "license_credential":("opaque",DOC,90,"application",False),
 "experience_years":("years",DOC,90,"application",False),
 "experience_detail":("opaque",DOC,90,"application",False),
 "travel_acceptance":("bool",OWNER,30,"application",False),
 "shift_acceptance":("bool",OWNER,30,"application",False),
 "onsite_acceptance":("bool",OWNER,30,"application",False),
 "physical_duties_acceptance":("bool",OWNER,30,"application",False),
 "pay_expectation":("opaque",OWNER,30,"application",False),
 "resume_attachment":("opaque",("packet_verified",),30,"application",False),
 "other_attestation":("opaque",OWNER,30,"application",False),
}
QKEYS=frozenset(("question_ref","field","scope_ref","context_ref","required","options_ref","decline_option_ref"))
EKEYS=frozenset(("field","scope_ref","context_ref","kind","value","source","verified_date","proof_ref","corrects_ref"))
class IntakeHeld(ValueError):pass

def _shape(row,keys):
    if type(row) is not dict or any(type(k) is not str for k in row) or set(row)!=keys:raise IntakeHeld("record_shape")
def _ref(value,name,optional=False):
    if optional and value is None:return None
    if type(value) is not str or not HEX.fullmatch(value):raise IntakeHeld(name)
    return value
def _day(value):
    if type(value) is not str or not DATE.fullmatch(value):raise IntakeHeld("date")
    try:return date.fromisoformat(value)
    except ValueError as exc:raise IntakeHeld("date") from exc
def _field(value):
    if type(value) is not str or value not in FIELDS:raise IntakeHeld("field")
    return value
def _choice(value,allowed,name):
    if type(value) is not str or value not in allowed:raise IntakeHeld(name)
    return value

def validate_question(row):
    _shape(row,QKEYS)
    field=_field(row["field"]);_,_,_,scope,voluntary=FIELDS[field]
    for k in ("question_ref","scope_ref","context_ref"):_ref(row[k],k)
    for k in ("options_ref","decline_option_ref"):_ref(row[k],k,optional=True)
    if type(row["required"]) is not bool:raise IntakeHeld("required")
    if row["decline_option_ref"] is not None and (not voluntary or row["options_ref"] is None or row["decline_option_ref"]==row["options_ref"]):
        raise IntakeHeld("decline_option")
    return dict(row)

def _value(kind,value):
    if kind=="opaque":_ref(value,"value")
    elif kind=="bool":
        if type(value) is not bool:raise IntakeHeld("value")
    elif kind=="years":
        if type(value) is not int or not 0<=value<=80:raise IntakeHeld("value")
    elif kind=="education":
        _choice(value,("none","high_school","trade_certificate","associate","bachelor","master","doctorate","other_verified"),"value")
    elif kind=="decline":
        _choice(value,("decline","owner_handoff"),"value")
    else:raise IntakeHeld("kind")

def validate_evidence(row,as_of):
    if type(row) is not dict or any(type(k) is not str for k in row) or set(row) not in (EKEYS,EKEYS|{"reconciles_refs"}):
        raise IntakeHeld("record_shape")
    field=_field(row["field"]);kind,sources,_,scope,_=FIELDS[field]
    _choice(row["kind"],(kind,),"kind")
    _choice(row["source"],sources,"source")
    _value(kind,row["value"])
    _ref(row["proof_ref"],"proof_ref")
    _ref(row["corrects_ref"],"corrects_ref",optional=True)
    if row["corrects_ref"]==row["proof_ref"]:raise IntakeHeld("self_correction")
    reconciles=row.get("reconciles_refs")
    if "reconciles_refs" in row:
        if type(reconciles) not in (list,tuple) or not 2<=len(reconciles)<=16 or row["corrects_ref"] is not None:
            raise IntakeHeld("reconciliation_shape")
        for value in reconciles:_ref(value,"reconciliation_ref")
        if len(set(reconciles))!=len(reconciles) or row["proof_ref"] in reconciles:
            raise IntakeHeld("reconciliation_shape")
    if (row["corrects_ref"] is not None or reconciles is not None) and row["source"]!="owner_confirmed" and not (field=="resume_attachment" and row["source"]=="packet_verified"):raise IntakeHeld("correction_owner_required")
    if scope=="profile":
        if row["scope_ref"] is not None or row["context_ref"] is not None:raise IntakeHeld("profile_scope")
    else:
        _ref(row["scope_ref"],"scope_ref")
        _ref(row["context_ref"],"context_ref")
    if _day(row["verified_date"])>as_of:raise IntakeHeld("future_evidence")
    clean=dict(row)
    if reconciles is not None:clean["reconciles_refs"]=tuple(reconciles)
    return clean

def _unique(rows,key,validator):
    if type(rows) not in (list,tuple):raise IntakeHeld("collection")
    out={}
    for row in rows:
        checked=validator(row);ref=checked[key]
        if ref in out and checked!=out[ref]:raise IntakeHeld("identity_conflict")
        out[ref]=checked
    return out

def resolve(questions,evidence,as_of):
    """Resolve typed local references and return one minimal required question batch.

    Question context binds canonical meaning, including exact jurisdiction, license,
    role experience, shift/travel/onsite terms or pay basis. It is not raw text.
    No evidence extraction, form filling, consent or external effect occurs.
    """
    today=_day(as_of)
    qrows=_unique(questions,"question_ref",validate_question)
    erows=_unique(evidence,"proof_ref",lambda x:validate_evidence(x,today))
    # A2: model corrections as a directed acyclic proof graph. Distinct
    # active heads from one ancestor are conflicting even if values coincide.
    # An explicit owner-approved reconciliation can name all conflicting heads.
    superseded=set();parents={};children={ref:[] for ref in erows}
    for ref,row in erows.items():
        prior=row["corrects_ref"]
        refs=tuple(row.get("reconciles_refs",())) if prior is None else (prior,)
        parents[ref]=refs
        for previous in refs:
            p=erows.get(previous)
            if (p is None or (row["field"],row["scope_ref"],row["context_ref"])!=(p["field"],p["scope_ref"],p["context_ref"])
                or _day(row["verified_date"])<_day(p["verified_date"])):
                raise IntakeHeld("correction_scope")
            superseded.add(previous);children[previous].append(ref)
    remaining={ref:len(refs) for ref,refs in parents.items()}
    ready=deque(sorted(ref for ref,n in remaining.items() if n==0));ancestry={}
    while ready:
        ref=ready.popleft();ancestors=set()
        for p in parents[ref]:ancestors.add(p);ancestors.update(ancestry[p])
        ancestry[ref]=ancestors
        for child in sorted(children[ref]):
            remaining[child]-=1
            if remaining[child]==0:ready.append(child)
    if len(ancestry)!=len(erows):raise IntakeHeld("correction_cycle")
    groups={}
    for row in qrows.values():
        # Exact field + intended application scope + exact canonical meaning.
        groups.setdefault((row["field"],row["scope_ref"],row["context_ref"]),[]).append(row)
    results=[]
    for (field,scope_ref,context_ref),rows in sorted(groups.items()):
        kind,_,max_age,scope,voluntary=FIELDS[field];required=any(q["required"] for q in rows)
        question_refs=sorted(q["question_ref"] for q in rows)
        options={(q["options_ref"],q["decline_option_ref"]) for q in rows}
        matched=[e for ref,e in erows.items() if ref not in superseded and e["field"]==field
                 and (scope=="profile" or (e["scope_ref"],e["context_ref"])==(scope_ref,context_ref))]
        fresh=[e for e in matched if (today-_day(e["verified_date"])).days<=max_age]
        # Never use older evidence to hide a stale explicit latest correction.
        values={e["value"] for e in matched}
        seen_ancestors=set();fork=False
        for item in matched:
            lineage=ancestry[item["proof_ref"]]
            if seen_ancestors.intersection(lineage):fork=True
            seen_ancestors.update(lineage)
        result=dict(field=field,scope_ref=scope_ref,context_ref=context_ref,question_refs=question_refs,
                    required=required,state="required_unresolved" if required else "optional_unanswered",
                    answer=None,proof_refs=[],ask_required=required)
        if len(options)!=1 or len(values)>1 or fork:
            result["state"]="conflict"
        elif matched and not fresh:
            result["state"]="stale"
        elif fresh:
            value=fresh[0]["value"];option,decline=next(iter(options))
            if voluntary:
                # No demographic value is inferred or copied. Only explicit
                # decline preference with the actual allowed option may resolve.
                if value=="decline" and decline is not None and option is not None:
                    result.update(state="optional_declined",answer=decline,proof_refs=sorted(e["proof_ref"] for e in fresh),ask_required=False)
                else:
                    result["state"]="required_unresolved" if required else "optional_unanswered"
            else:
                result.update(state="resolved",answer=value,proof_refs=sorted(e["proof_ref"] for e in fresh),ask_required=False)
        elif scope=="application" and any(e["field"]==field for e in erows.values()):
            result["state"]="scope_mismatch"
        results.append(result)
    batch={}
    for row in results:
        if not row["ask_required"]:continue
        field=row["field"]
        scope_key=None if FIELDS[field][3]=="profile" else row["scope_ref"]
        key=(field,scope_key,row["context_ref"])
        item=batch.setdefault(key,{"field":field,"scope_refs":set(),"context_ref":row["context_ref"],"question_refs":set(),"states":set()})
        item["scope_refs"].add(row["scope_ref"]);item["question_refs"].update(row["question_refs"]);item["states"].add(row["state"])
    required=[]
    for item in batch.values():
        scopes=sorted(item["scope_refs"]);states=sorted(item["states"])
        required.append({"field":item["field"],"scope_ref":scopes[0] if len(scopes)==1 else None,"scope_refs":scopes,
                         "context_ref":item["context_ref"],"question_refs":sorted(item["question_refs"]),
                         "state":states[0] if len(states)==1 else "conflict","states":states})
    return {"schema":SCHEMA,"fields":results,"questions_required":required}

_READBACK_KEYS=frozenset(("question_ref","field","scope_ref","context_ref","observed_answer","receipt_ref","session_ref"))
_PROFILE_KEYS=frozenset(("scope_ref","session_ref","receipt_ref","fresh_session","persisted"))

def verify_profile_readback(questions,evidence,as_of,readbacks,profile_receipt):
    """Check exact persisted answer observations after fresh-session readback.

    The caller must independently verify real portal session and receipt custody;
    this function checks supplied evidence shape and identity, never saves or retries.
    """
    plan=resolve(questions,evidence,as_of)
    _shape(profile_receipt,_PROFILE_KEYS)
    for key in ("scope_ref","session_ref","receipt_ref"):_ref(profile_receipt[key],key)
    if type(profile_receipt["fresh_session"]) is not bool or type(profile_receipt["persisted"]) is not bool:
        raise IntakeHeld("profile_receipt_shape")
    if plan["questions_required"]:
        return {"state":"held","reason":"required_fields_unresolved","replay":False}
    if not profile_receipt["fresh_session"] or not profile_receipt["persisted"]:
        return {"state":"held","reason":"profile_persistence_unverified","replay":False}
    # A2: preexisting source/correction proof is not fresh-session or
    # independent field/profile observation evidence.
    prior_refs=set()
    for item in evidence:
        prior_refs.add(item["proof_ref"])
        if item["corrects_ref"] is not None:prior_refs.add(item["corrects_ref"])
        prior_refs.update(item.get("reconciles_refs",()))
    if (profile_receipt["session_ref"]==profile_receipt["receipt_ref"]
        or profile_receipt["session_ref"] in prior_refs or profile_receipt["receipt_ref"] in prior_refs):
        raise IntakeHeld("profile_receipt_alias")
    expected={}
    for row in plan["fields"]:
        if row["scope_ref"]!=profile_receipt["scope_ref"]:raise IntakeHeld("profile_scope_mismatch")
        if row["answer"] is not None:
            for qref in row["question_refs"]:expected[qref]=row
    if not expected:
        return {"state":"held","reason":"no_answer_observations","replay":False}
    def validator(row):
        _shape(row,_READBACK_KEYS);field=_field(row["field"])
        for key in ("question_ref","scope_ref","context_ref","receipt_ref","session_ref"):_ref(row[key],key)
        if row["question_ref"] not in expected:raise IntakeHeld("unexpected_readback")
        exp=expected[row["question_ref"]]
        actual=row["observed_answer"]
        if exp["state"]=="optional_declined":_ref(actual,"observed_answer")
        else:_value(FIELDS[field][0],actual)
        return dict(row)
    observed=_unique(readbacks,"question_ref",validator)
    if set(observed)!=set(expected):
        return {"state":"held","reason":"field_readback_incomplete","replay":False}
    receipts=set()
    for qref,row in observed.items():
        exp=expected[qref]
        if (row["field"],row["scope_ref"],row["context_ref"],row["session_ref"])!=(exp["field"],exp["scope_ref"],exp["context_ref"],profile_receipt["session_ref"]):
            raise IntakeHeld("field_readback_scope")
        if row["receipt_ref"] in receipts or row["receipt_ref"] in prior_refs or row["receipt_ref"] in (profile_receipt["receipt_ref"],profile_receipt["session_ref"]):
            raise IntakeHeld("field_receipt_alias")
        receipts.add(row["receipt_ref"])
        if type(row["observed_answer"]) is not type(exp["answer"]) or row["observed_answer"]!=exp["answer"]:
            return {"state":"held","reason":"field_value_mismatch","replay":False}
    return {"state":"readback_verified","verified_fields":len(expected),"replay":False}
