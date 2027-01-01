"""Original Astra source: local, deterministic application preparation swarm.

The coordinator has no submit, message, browser input or credential operation.
Role ports are mounted by the integrating application, not by untrusted data.
"""
from dataclasses import dataclass
import hashlib
import json
import re
import sqlite3
from contextlib import contextmanager
from typing import Protocol

ROLES = ("research", "resume_verify", "application_draft", "portal_review", "receipt_reconcile")
PREPARED = ("source_verified", "resume_verified", "draft_prepared", "portal_reviewed", "receipt_observed")
MODES = ("read", "read", "local_draft", "read_only_portal", "receipt_read")
HEX = re.compile(r"[0-9a-f]{64}\Z")
PROVIDER = re.compile(r"[a-z][a-z0-9_]{0,63}\Z")

class Held(ValueError):
    """No effect may be inferred or repeated."""

def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()

def token(value):
    if type(value) is not str or not HEX.fullmatch(value):
        raise Held("invalid_opaque_reference")
    return value

@dataclass(frozen=True)
class Work:
    run: str
    job: str
    profile: str
    role: str
    mode: str
    work_id: str

@dataclass(frozen=True)
class Admission:
    work_id: str
    provider: str
    mode: str
    allowed: bool

@dataclass(frozen=True)
class Receipt:
    work_id: str
    provider: str
    result: str
    evidence_sha256: str

class Port(Protocol):
    provider_id: str
    def admit(self, work: Work) -> Admission: ...
    def execute(self, work: Work, admission: Admission) -> Receipt: ...

def plan(job, profile):
    job, profile = token(job), token(profile)
    run = digest(["expedient_swarm_v1", job, profile])
    return tuple(Work(run,job,profile,role,mode,digest([run,role,mode])) for role,mode in zip(ROLES,MODES))

# Exact A1-compatible dedicated journal schema. No migration or unexpected objects.
_SCHEMA = (
    "CREATE TABLE swarm_runs(job TEXT PRIMARY KEY, profile TEXT NOT NULL, run TEXT NOT NULL UNIQUE)",
    "CREATE TABLE swarm_steps(run TEXT NOT NULL REFERENCES swarm_runs(run), n INTEGER NOT NULL, work TEXT NOT NULL UNIQUE, state TEXT NOT NULL, provider TEXT, evidence TEXT, PRIMARY KEY(run,n))",
)
def _schema_rows(db, schema):
    return tuple(db.execute(f"SELECT type,name,tbl_name,sql FROM {schema}.sqlite_schema ORDER BY type,name").fetchall())

def _expected_schema():
    db=sqlite3.connect(":memory:")
    try:
        for statement in _SCHEMA:db.execute(statement)
        return _schema_rows(db,"main")
    finally:db.close()

class SchemaHeld(Held):
    """Dedicated journal schema or connection no longer verified."""

class Coordinator:
    """One canonical job in one local journal. No retries after uncertainty.

    A mounted protected port must supply current owner admission and actual
    evidence. This journal cannot establish native provider identity itself.
    """
    def __init__(self, path):
        self.db=sqlite3.connect(path, isolation_level=None, timeout=5)
        self.db.execute("PRAGMA foreign_keys=ON")
        self._expected=_expected_schema()
        self._blocked=False
        self._durability=None
        try:
            self._durability=self._read_durability()
            with self._transaction():
                self._connection_guard()
                actual=_schema_rows(self.db,"main")
                if not actual:
                    for statement in _SCHEMA:self.db.execute(statement)
                self._guard()
        except (SchemaHeld,sqlite3.Error):
            self._blocked=True
    def close(self): self.db.close()
    @contextmanager
    def _transaction(self):
        if self.db.in_transaction:raise SchemaHeld("caller_transaction_active")
        self._durability_guard()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self._durability_guard()
            yield
            self._durability_guard()
            self.db.execute("COMMIT")
            self._durability_guard()
        except BaseException:
            if self.db.in_transaction:
                try:self.db.execute("ROLLBACK")
                except sqlite3.Error:self._blocked=True
            raise
    def _read_durability(self):
        """Astra A3: inspect exact main journal and connection sync policy.
        FULL/EXTRA only; ordinary disk rollback or WAL modes only.
        Do not change these settings or assert hardware power-loss guarantees.
        """
        mode=self.db.execute("PRAGMA main.journal_mode").fetchone()
        sync=self.db.execute("PRAGMA main.synchronous").fetchone()
        if (type(mode) is not tuple or len(mode)!=1 or type(mode[0]) is not str or mode[0] not in ("delete","truncate","persist","wal")
            or type(sync) is not tuple or len(sync)!=1 or type(sync[0]) is not int or sync[0] not in (2,3)):
            raise SchemaHeld("journal_durability_unapproved")
        return mode[0],sync[0]
    def _durability_guard(self):
        try:
            if self._blocked or self._read_durability()!=self._durability:
                raise SchemaHeld("journal_durability_drift")
        except (SchemaHeld,sqlite3.Error):
            self._blocked=True
            raise
    def _connection_guard(self):
        names={row[1] for row in self.db.execute("PRAGMA database_list")}
        if not names.issubset({"main","temp"}) or _schema_rows(self.db,"temp") or self.db.execute("PRAGMA foreign_keys").fetchone()!=(1,):
            raise SchemaHeld("journal_connection_conflict")
    def _guard(self):
        if self._blocked:raise SchemaHeld("journal_quarantined")
        self._durability_guard()
        self._connection_guard()
        if _schema_rows(self.db,"main")!=self._expected:
            self._blocked=True
            raise SchemaHeld("journal_schema_conflict")
    def open(self,job,profile):
        works=plan(job,profile)
        with self._transaction():
            self._guard()
            row=self.db.execute("SELECT profile,run FROM main.swarm_runs WHERE job=?",(job,)).fetchone()
            if row is None:
                if self.db.execute("INSERT INTO main.swarm_runs VALUES(?,?,?)",(job,profile,works[0].run)).rowcount!=1:raise Held("journal_insert_held")
                for i,w in enumerate(works):
                    if self.db.execute("INSERT INTO main.swarm_steps VALUES(?,?,?,'pending',NULL,NULL)",(w.run,i,w.work_id)).rowcount!=1:raise Held("journal_insert_held")
            elif row!=(profile,works[0].run): raise Held("job_already_reserved")
            self._rows(works)
        return works
    def _rows(self,works):
        self._guard()
        w0=works[0]
        if self.db.execute("SELECT profile,run FROM main.swarm_runs WHERE job=?",(w0.job,)).fetchall()!=[(w0.profile,w0.run)]:raise Held("journal_run_conflict")
        rows=self.db.execute("SELECT n,work,state,provider,evidence FROM main.swarm_steps WHERE run=? ORDER BY n",(w0.run,)).fetchall()
        if len(rows)!=len(works):raise Held("journal_incomplete")
        pending=False
        for i,(n,w,state,p,e) in enumerate(rows):
            if n!=i or w!=works[i].work_id or state not in ("pending","unknown","verified","held"):raise Held("journal_conflict")
            if pending and state!="pending":raise Held("journal_order_conflict")
            if state=="pending":
                if p is not None or e is not None:raise Held("journal_conflict")
                pending=True
            elif state=="verified":
                if type(p) is not str or not PROVIDER.fullmatch(p):raise Held("journal_conflict")
                token(e)
            else:
                if type(p) is not str or not PROVIDER.fullmatch(p) or e is not None:raise Held("journal_conflict")
                pending=True
        return rows
    def _observe(self,works):
        with self._transaction():return self._rows(works)
    def _transition(self,works,rows,i,new_state,pid,evidence):
        """Require one exact affected row and every before/after row unchanged
        except the intended state. Verify inside transaction and after commit."""
        row=rows[i];w=works[i];expected=list(rows)
        expected[i]=(i,w.work_id,new_state,pid,evidence)
        with self._transaction():
            if self._rows(works)!=rows:raise Held("journal_state_drift")
            count=self.db.execute("UPDATE main.swarm_steps SET state=?,provider=?,evidence=? WHERE run=? AND n=? AND work=? AND state=? AND provider IS ? AND evidence IS ?",(new_state,pid,evidence,w.run,i,w.work_id,row[2],row[3],row[4])).rowcount
            if count!=1 or self._rows(works)!=expected:raise Held("journal_transition_unverified")
        if self._observe(works)!=expected:
            self._blocked=True
            raise Held("journal_commit_unverified")
        return expected
    def status(self,job,profile):
        works=plan(job,profile);rows=self._observe(works)
        return tuple((w.role,row[2]) for w,row in zip(works,rows))
    def advance(self,job,profile,ports):
        try:
            works=self.open(job,profile);rows=self._observe(works)
        except SchemaHeld:return "reconcile_required"
        row=next((r for r in rows if r[2]!="verified"),None)
        if row is None:return "receipt_observed"
        i,_,st,_,_=row;w=works[i]
        if st!="pending":return "reconcile_required"
        port=ports.get(w.role)
        if port is None:return "provider_unavailable"
        pid=port.provider_id
        if type(pid) is not str or not PROVIDER.fullmatch(pid):return "provider_unavailable"
        # Persist and inspect uncertainty before any provider can act.
        try:claimed=self._transition(works,rows,i,"unknown",pid,None)
        except (Held,sqlite3.Error):return "reconcile_required"
        try:
            grant=port.admit(w)
            if (type(grant) is not Admission or type(grant.allowed) is not bool or any(type(v) is not str for v in (grant.work_id,grant.provider,grant.mode)) or grant.work_id!=w.work_id or grant.provider!=pid or grant.mode!=w.mode or not grant.allowed):
                self._transition(works,claimed,i,"held",pid,None)
                return "approval_held"
            if self._observe(works)!=claimed:
                self._blocked=True
                return "reconcile_required"
            self._durability_guard()
            receipt=port.execute(w,grant)
            if type(receipt) is not Receipt or any(type(v) is not str for v in (receipt.work_id,receipt.provider,receipt.result,receipt.evidence_sha256)) or receipt.work_id!=w.work_id or receipt.provider!=pid or receipt.result!=PREPARED[i]:
                return "reconcile_required"
            e=token(receipt.evidence_sha256)
            self._transition(works,claimed,i,"verified",pid,e)
            return PREPARED[i]
        except Exception:
            return "reconcile_required"
