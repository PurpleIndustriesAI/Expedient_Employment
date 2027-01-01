"""Astra source-only local SQLite durability profiles, fictional providers."""
import sqlite3,tempfile,unittest
from pathlib import Path
from expedient_swarm import Coordinator,Admission,Receipt,digest,PREPARED
J=digest(['fictional job']);P=digest(['fictional profile'])
class Port:
 provider_id='fixture_provider'
 def __init__(self,after=None):self.calls=0;self.after=after
 def admit(self,w):return Admission(w.work_id,self.provider_id,w.mode,True)
 def execute(self,w,g):
  self.calls+=1
  if self.after:self.after()
  return Receipt(w.work_id,self.provider_id,PREPARED[0],digest(['fictional evidence']))
class Fresh(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.path=Path(self.t.name)/'fixture.db';self.c=Coordinator(self.path);self.addCleanup(self.c.close)
 def test_normal_and_off_and_no_silent_repair(self):
  self.c.open(J,P);self.c.db.execute('PRAGMA main.synchronous=NORMAL');f=Port()
  self.assertEqual(self.c.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,0)
  self.assertEqual(self.c.db.execute('PRAGMA main.synchronous').fetchone(),(1,))
  self.c.db.execute('PRAGMA main.synchronous=FULL')
  self.assertEqual(self.c.advance(J,P,{'research':f}),'reconcile_required')
 def test_approved_mode_drift_requires_new_checked_connection(self):
  self.c.open(J,P);f=Port();self.assertEqual(self.c.db.execute('PRAGMA main.journal_mode=WAL').fetchone(),('wal',))
  self.assertEqual(self.c.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,0)
  self.assertEqual(self.c.db.execute('PRAGMA main.journal_mode').fetchone(),('wal',))
  other=Coordinator(self.path);self.addCleanup(other.close)
  self.assertEqual(other.advance(J,P,{'research':f}),'source_verified');self.assertEqual(f.calls,1)
 def test_late_after_effect_off_leaves_unknown_no_replay(self):
  f=Port(lambda:self.c.db.execute('PRAGMA main.synchronous=OFF'))
  self.assertEqual(self.c.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,1)
  self.assertEqual(self.c.db.execute('PRAGMA main.synchronous').fetchone(),(0,))
  with sqlite3.connect(self.path) as db:self.assertEqual(db.execute('SELECT state FROM swarm_steps WHERE n=0').fetchone(),('unknown',))
  other=Coordinator(self.path);self.addCleanup(other.close)
  self.assertEqual(other.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,1)
 def test_unsupported_memory_initialization_held(self):
  other=Coordinator(':memory:');self.addCleanup(other.close);f=Port()
  self.assertEqual(other.advance(J,P,{'research':f}),'reconcile_required');self.assertEqual(f.calls,0)
  self.assertEqual(other.db.execute("SELECT name FROM sqlite_schema WHERE type='table'").fetchall(),[])
