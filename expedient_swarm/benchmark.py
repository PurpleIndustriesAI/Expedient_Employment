"""Astra: deterministic stage benchmark schema. No execution or authority."""
import hashlib
import json
import re
from datetime import datetime, timezone

SCHEMA = "expedient_benchmark_v1"
# Stage: (expected result, nominal access, supported tool classes)
STAGES = {
    "discover": ("postings_found", "public_read", ("public_get","browser_read","provider_port")),
    "research": ("source_verified", "public_read", ("public_get","browser_read","provider_port")),
    "duplicate_check": ("duplicate_state_verified", "local_read", ("sqlite_read","ledger_read","provider_port")),
    "role_route": ("roles_planned", "local_read", ("planner","provider_port")),
    "employer_context": ("employer_context_verified", "public_read", ("public_get","browser_read","provider_port")),
    "adjacent_evidence": ("adjacent_evidence_verified", "local_read", ("document_read","matcher","provider_port")),
    "rank": ("rank_evidence_verified", "local_read", ("matcher","provider_port")),
    "match_screen": ("fit_evidence_verified", "local_read", ("matcher","provider_port")),
    "resume_verify": ("resume_verified", "local_read", ("document_read","provider_port")),
    "application_draft": ("draft_prepared", "local_write", ("document_render","provider_port")),
    "ats_validate": ("ats_readback", "local_read", ("document_read","matcher","provider_port")),
    "visual_validate": ("visual_readback", "local_read", ("document_read","provider_port")),
    "portal_review": ("portal_reviewed", "public_read", ("browser_read","public_get","provider_port")),
    "approval_check": ("authorization_verified", "receipt_read", ("approval_read","provider_port")),
    "application_submit": ("submission_issued", "owner_action", ("owner_portal",)),
    "receipt_reconcile": ("receipt_observed", "receipt_read", ("receipt_read","ledger_read","provider_port")),
    "ledger_update": ("ledger_readback", "local_write", ("ledger_write","provider_port")),
}
AGENTS = frozenset(("orion","core_bot","astra","codex","qwen","human","unknown"))
MODELS = frozenset(("unknown","verified_ref","not_applicable"))
TOOLS = frozenset(tool for _,_,tools in STAGES.values() for tool in tools)
EXECUTIONS = frozenset(("live","mock","source"))
LAYERS = frozenset(("connector","native","local","fixture","source"))
OUTCOMES = frozenset(("pass","fail","held","unknown","skipped"))
FAILURES = frozenset(("access_unavailable","provider_unmounted","duplicate","authorization_missing",
                      "timeout","input_invalid","validation_failed","identity_drift","receipt_missing",
                      "delivery_uncertain","scope_conflict","unsupported","cancelled","unknown"))
NONPASS_OBSERVED = frozenset(("not_run","access_held","duplicate_held","authorization_held",
                             "readback_failed","provider_held","effect_unknown","validation_held"))
HEX = re.compile(r"[0-9a-f]{64}\Z")
UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}Z\Z")
KEYS = frozenset(("schema","job_ref","run_ref","stage","attempt","agent","model","model_ref","tool",
                  "tool_ref","execution","layer","scope","source_ref","started_utc","ended_utc",
                  "elapsed_ns","call_count","expected","observed","outcome","failure","access",
                  "authorization","authorization_ref","evidence_ref","receipt_ref","event_id"))
MAX_NS=86_400_000_000_000

class BenchmarkHeld(ValueError):
    """Invalid or conflicting benchmark custody. Does not authorize any effect."""

def _exact(value,allowed,name):
    if type(value) is not str or value not in allowed:
        raise BenchmarkHeld(name)
    return value

def _ref(value,name,optional=False):
    if optional and value is None:return None
    if type(value) is not str or not HEX.fullmatch(value):raise BenchmarkHeld(name)
    return value

def _integer(value,min_value,max_value,name):
    if type(value) is not int or not min_value <= value <= max_value:raise BenchmarkHeld(name)
    return value

def _utc(value):
    if type(value) is not str or not UTC.fullmatch(value):raise BenchmarkHeld("timestamp")
    try:return datetime.fromisoformat(value[:-1]+"+00:00").astimezone(timezone.utc)
    except ValueError as exc:raise BenchmarkHeld("timestamp") from exc

def _digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()

def event_id(row):
    """Stage + attempt establish identity independent of outcome and worker."""
    return _digest([SCHEMA,row["job_ref"],row["run_ref"],row["stage"],row["attempt"]])

def validate(row):
    if type(row) is not dict or any(type(k) is not str for k in row) or set(row)!=KEYS:
        raise BenchmarkHeld("event_shape")
    _exact(row["schema"],(SCHEMA,),"schema")
    for k in ("job_ref","run_ref","source_ref","event_id"):_ref(row[k],k)
    _integer(row["attempt"],1,1_000_000,"attempt")
    _integer(row["elapsed_ns"],0,MAX_NS,"elapsed_ns")
    _integer(row["call_count"],0,100_000,"call_count")
    if _utc(row["ended_utc"]) < _utc(row["started_utc"]):raise BenchmarkHeld("wall_clock_order")
    stage=_exact(row["stage"],STAGES,"stage")
    expected,access,tools=STAGES[stage]
    _exact(row["expected"],(expected,),"expected")
    _exact(row["access"],(access,),"access")
    _exact(row["agent"],AGENTS,"agent")
    model=_exact(row["model"],MODELS,"model")
    _ref(row["model_ref"],"model_ref",optional=model!="verified_ref")
    if model!="verified_ref" and row["model_ref"] is not None:raise BenchmarkHeld("model_identity")
    _exact(row["tool"],tools,"tool")
    _ref(row["tool_ref"],"tool_ref",optional=True)
    execution=_exact(row["execution"],EXECUTIONS,"execution")
    layer=_exact(row["layer"],LAYERS,"layer")
    scope=_exact(row["scope"],("fictional","public_technical","private_operational"),"scope")
    if execution=="live":
        if layer not in ("connector","native","local") or scope=="fictional":raise BenchmarkHeld("live_scope")
        if access=="owner_action" and scope!="private_operational":raise BenchmarkHeld("submission_scope")
    elif scope!="fictional" or (execution,layer) not in (("mock","fixture"),("source","source")):
        raise BenchmarkHeld("nonlive_scope")
    outcome=_exact(row["outcome"],OUTCOMES,"outcome")
    auth=_exact(row["authorization"],("not_required","verified","held","unknown"),"authorization")
    for k in ("authorization_ref","evidence_ref","receipt_ref"):_ref(row[k],k,optional=True)
    if (auth=="verified")!=(row["authorization_ref"] is not None):raise BenchmarkHeld("authorization_evidence")
    # A2: approval proof has a different identity from effect evidence and
    # independent receipt. A single proof cannot play both roles.
    if row["authorization_ref"] is not None and row["authorization_ref"] in (row["evidence_ref"],row["receipt_ref"]):
        raise BenchmarkHeld("authorization_effect_alias")
    if outcome=="pass":
        _exact(row["observed"],(expected,),"observed")
        if row["failure"] is not None or row["evidence_ref"] is None or auth in ("held","unknown"):
            raise BenchmarkHeld("pass_evidence")
        if (stage=="approval_check" or (execution=="live" and (scope=="private_operational" or access=="local_write"))) and auth!="verified":
            raise BenchmarkHeld("current_authorization_required")
        if access=="owner_action":
            if auth!="verified" or row["receipt_ref"] is None or row["receipt_ref"]==row["evidence_ref"]:
                raise BenchmarkHeld("submission_receipt")
            if execution=="live" and scope!="private_operational":raise BenchmarkHeld("submission_scope")
        elif access=="receipt_read" and row["receipt_ref"] is None:
            raise BenchmarkHeld("receipt_evidence")
        # A3: original effect evidence and independent reconciliation
        # observation are distinct; reading a prior event receipt as evidence
        # remains valid if this event carries its own observation receipt.
        if stage=="receipt_reconcile" and row["receipt_ref"]==row["evidence_ref"]:
            raise BenchmarkHeld("reconciliation_receipt_alias")
        if execution=="live" and row["call_count"]==0:raise BenchmarkHeld("live_no_call")
    else:
        _exact(row["observed"],NONPASS_OBSERVED,"observed")
        _exact(row["failure"],FAILURES,"failure")
        if outcome=="skipped" and (row["call_count"]!=0 or row["observed"]!="not_run"):
            raise BenchmarkHeld("skipped_effect")
        if outcome=="unknown" and row["observed"]!="effect_unknown":raise BenchmarkHeld("uncertain_effect")
        if row["receipt_ref"] is not None:raise BenchmarkHeld("unverified_receipt")
    if row["event_id"]!=event_id(row):raise BenchmarkHeld("event_identity")
    return dict(row)

def make_event(fields):
    if type(fields) is not dict or any(type(k) is not str for k in fields) or set(fields)!=KEYS-{"event_id"}:
        raise BenchmarkHeld("event_shape")
    row=dict(fields)
    # Type validation first for fields used in digest; no custom object callbacks.
    for key in ("job_ref","run_ref"):_ref(row[key],key)
    _exact(row["stage"],STAGES,"stage");_integer(row["attempt"],1,1_000_000,"attempt")
    _exact(row["execution"],EXECUTIONS,"execution");_exact(row["layer"],LAYERS,"layer")
    row["event_id"]=event_id(row)
    return validate(row)

def unique_events(rows):
    """Exact duplicate is idempotent; conflicting event is never overwritten."""
    if type(rows) not in (tuple,list):raise BenchmarkHeld("event_collection")
    seen={}
    for row in rows:
        clean=validate(row)
        key=clean["event_id"]
        if key in seen and clean!=seen[key]:raise BenchmarkHeld("duplicate_event_conflict")
        seen[key]=clean
    ordered=tuple(seen[k] for k in sorted(seen))
    receipts={}; submission_grants={}; approvals=set(); effects=set()
    for row in ordered:
        event=row["event_id"];receipt=row["receipt_ref"];grant=row["authorization_ref"]
        if grant is not None:approvals.add(grant)
        if row["evidence_ref"] is not None:effects.add(row["evidence_ref"])
        if receipt is not None:
            if receipt in receipts:raise BenchmarkHeld("duplicate_receipt_custody")
            receipts[receipt]=event
        if (row["execution"]=="live" and row["stage"]=="application_submit" and grant is not None
            and (row["outcome"] in ("pass","unknown") or row["call_count"]>0)):
            if grant in submission_grants:raise BenchmarkHeld("duplicate_submission_authorization")
            submission_grants[grant]=event
    if approvals.intersection(receipts) or approvals.intersection(effects):raise BenchmarkHeld("authorization_effect_alias")
    return ordered

def summarize(rows):
    """Aggregate attempts only, with exact separate model/tool revision groups.

    Model and tool fingerprints are derived from opaque refs, never raw labels or
    evidence. Unknown model revisions remain unknown. Real discovery tallies are
    separate and require explicit canonical observations plus ledger evidence.
    """
    groups={}
    keys=("execution","layer","scope","stage","outcome","agent","model","model_group","tool","tool_group")
    for row in unique_events(rows):
        model_group=_digest(["model_group_v1",row["model_ref"]]) if row["model_ref"] is not None else "unknown"
        tool_group=_digest(["tool_group_v1",row["tool_ref"]]) if row["tool_ref"] is not None else "unknown"
        key=tuple(row[k] for k in ("execution","layer","scope","stage","outcome","agent","model"))+(model_group,row["tool"],tool_group)
        count,total,calls=groups.get(key,(0,0,0))
        groups[key]=(count+1,total+row["elapsed_ns"],calls+row["call_count"])
    return tuple(dict(zip(keys,k))|{"count":v[0],"elapsed_ns":v[1],"call_count":v[2]} for k,v in sorted(groups.items()))

_DISCOVERY_KEYS=frozenset(("discovery_event_id","canonical_ref","observation_ref","ledger_state","ledger_event_id"))

def discovery_tally(events,observations,run_ref):
    """A2 distinct canonical job tally for one actual discovery run.

    A known classification requires an actual duplicate-check pass for the
    same run and opaque canonical job. An unknown has no ledger proof. The
    classification itself is verified externally against the ledger evidence;
    this validator cannot authenticate the evidence. No URL or applicant data.
    """
    _ref(run_ref,"run_ref")
    indexed={r["event_id"]:r for r in unique_events(events)}
    if type(observations) not in (tuple,list):raise BenchmarkHeld("discovery_observations")
    known={}; proof_bindings={}
    for item in observations:
        if type(item) is not dict or any(type(k) is not str for k in item) or set(item)!=_DISCOVERY_KEYS:
            raise BenchmarkHeld("discovery_observation_shape")
        source=_ref(item["discovery_event_id"],"discovery_event_id")
        canonical=_ref(item["canonical_ref"],"canonical_ref")
        observed=_ref(item["observation_ref"],"observation_ref")
        if observed in proof_bindings and proof_bindings[observed]!=canonical:
            raise BenchmarkHeld("discovery_observation_alias")
        proof_bindings[observed]=canonical
        state=_exact(item["ledger_state"],("new","rediscovery","unknown"),"ledger_state")
        ledger=_ref(item["ledger_event_id"],"ledger_event_id",optional=state=="unknown")
        discovery=indexed.get(source)
        if (discovery is None or discovery["run_ref"]!=run_ref or discovery["stage"]!="discover"
            or discovery["outcome"]!="pass" or discovery["execution"]!="live"):
            raise BenchmarkHeld("discovery_event_unverified")
        if state=="unknown":
            if ledger is not None:raise BenchmarkHeld("unknown_ledger_proof")
        else:
            record=indexed.get(ledger)
            if (record is None or record["run_ref"]!=run_ref or record["job_ref"]!=canonical
                or record["stage"]!="duplicate_check" or record["execution"]!="live"
                or record["scope"]!="private_operational" or record["outcome"]!="pass"
                or record["authorization"]!="verified" or record["evidence_ref"] is None):
                raise BenchmarkHeld("canonical_ledger_unverified")
        entry=known.setdefault(canonical,{"observations":set(),"states":set()})
        entry["observations"].add((source,observed,state,ledger))
        if state!="unknown":entry["states"].add(state)
    counts={"new":0,"rediscovery":0,"unknown":0}
    conflicts=0
    for entry in known.values():
        states=entry["states"]
        if len(states)==1:counts[next(iter(states))]+=1
        else:
            counts["unknown"]+=1
            if len(states)>1:conflicts+=1
    return {"distinct_canonical":len(known),"net_new":counts["new"],"rediscovery":counts["rediscovery"],
            "unknown":counts["unknown"],"classification_conflicts":conflicts}
