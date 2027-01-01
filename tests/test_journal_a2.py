"""Astra fictional exact schema and durable transition controls."""
import sqlite3,tempfile,unittest
from pathlib import Path
from expedient_swarm import Coordinator,Admission,Receipt,plan,digest,Held,PREPARED
J=digest(['fictional job']);P=digest(['fictional profile'])
class Port:
 provider_id='fixture_provider'
 def __init__(self,after=None):self.calls=0;self.after=after
 def admit(self,w):return Admission(w.work_id,self.provider_id,w.mode,True)
 def execute(self,w,g):
  self.calls+=1
  if self.after:self.after()
  return Receipt(w.work_id,self.provider_id,PREPARED[0],digest(['fictional evidence']))
UNDO="CREATE TRIGGER undo_settlement AFTER UPDATE OF state ON swarm_steps WHEN NEW.state='verified' BEGIN UPDATE swarm_steps SET state='pending',provider=NULL,evidence=NULL WHERE run=NEW.run AND n=NEW.n; END"
class Fresh(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.path=Path(self.t.name)/'fixture.db';self.c=Coordinator(self.path);self.addCleanup(self.c.close)
 def test_preexisting_settlement_trigger_held_before_dispatch(self):
  self.c.open(J,P);self.c.db.execute(UNDO);f=Port()
  self.assertEqual(self.c.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,0)
  other=Coordinator(self.path);self.addCleanup(other.close);self.assertEqual(other.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,0)
 def test_late_settlement_trigger_held_after_one_effect_no_replay(self):
  self.c.open(J,P)
  def late():
   with sqlite3.connect(self.path) as other:other.execute(UNDO)
  f=Port(late)
  self.assertEqual(self.c.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,1)
  with sqlite3.connect(self.path) as other:
   self.assertEqual(other.execute("SELECT state FROM swarm_steps WHERE n=0").fetchone(),('unknown',));other.execute('DROP TRIGGER undo_settlement')
  other=Coordinator(self.path);self.addCleanup(other.close);self.assertEqual(other.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,1)
 def test_temp_shadow_and_attached_held(self):
  self.c.open(J,P);self.c.db.execute('CREATE TEMP TABLE swarm_steps(x)');f=Port()
  self.assertEqual(self.c.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,0)
  self.c.db.execute('DROP TABLE temp.swarm_steps');self.c.db.execute("ATTACH DATABASE ':memory:' AS foreign_scope")
  self.assertEqual(self.c.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,0)
 def test_missing_table_is_not_reinitialized(self):
  self.c.open(J,P);self.c.db.execute('DROP TABLE swarm_steps');other=Coordinator(self.path);self.addCleanup(other.close);f=Port()
  self.assertEqual(other.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,0)
  self.assertEqual(other.db.execute("SELECT name FROM sqlite_schema WHERE name='swarm_steps'").fetchall(),[])
 def test_existing_exact_a1_schema_reopens_without_migration(self):
  with sqlite3.connect(self.path) as db:
   pass
  self.c.close();self.path.unlink()
  with sqlite3.connect(self.path) as db:
   db.execute("CREATE TABLE IF NOT EXISTS swarm_runs(job TEXT PRIMARY KEY, profile TEXT NOT NULL, run TEXT NOT NULL UNIQUE)")
   db.execute("CREATE TABLE IF NOT EXISTS swarm_steps(run TEXT NOT NULL REFERENCES swarm_runs(run), n INTEGER NOT NULL, work TEXT NOT NULL UNIQUE, state TEXT NOT NULL, provider TEXT, evidence TEXT, PRIMARY KEY(run,n))")
  other=Coordinator(self.path);self.addCleanup(other.close);self.assertEqual(other.advance(J,P,{'research':Port()}),'source_verified')
 def test_unexpected_trigger_during_admit_never_executes(self):
  f=Port()
  def admit(w):
   with sqlite3.connect(self.path) as other:other.execute(UNDO)
   return Admission(w.work_id,f.provider_id,w.mode,True)
  f.admit=admit
  self.assertEqual(self.c.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,0)
 def test_external_active_transaction_is_not_rolled_back(self):
  self.c.open(J,P);self.c.db.execute('BEGIN');f=Port()
  self.assertEqual(self.c.advance(J,P,{'research':f}),'reconcile_required');self.assertTrue(self.c.db.in_transaction);self.assertEqual(f.calls,0)
  self.c.db.execute('ROLLBACK')
