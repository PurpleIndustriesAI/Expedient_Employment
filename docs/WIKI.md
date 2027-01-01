# Swarm knowledge map

Default workflow
  Research: source existence, date and role evidence
  Resume verification: truthful evidence and fit
  Application drafting: local packet and unresolved fields
  Portal review: read only, exact employer destination
  Receipt reconciliation: independently observed owner authorized outcome

Each step has one exact work ID, a mounted provider, current admission, a durable claim, and a typed evidence receipt. Absent or uncertain providers hold the workflow. No automatic application submission.

A2: dedicated local SQLite journal admits only the exact schema and no triggers, attached databases or temporary objects. Claim and settlement require exactly one expected affected row, full scoped before and after readback, transaction commit and postcommit readback. Unexpected schema or uncertain effect holds; a late trigger after one provider call leaves the claim unknown. Do not retry, migrate or repair unknown state automatically. This is ordinary local custody, not protection against arbitrary external database replacement.

A3: inspect and pin the exact main SQLite durability profile on the owned journal connection. Disk rollback journal modes DELETE, TRUNCATE, PERSIST or WAL require FULL or EXTRA synchronization. OFF, NORMAL, MEMORY, unsupported or changed settings hold without silent reset. Check before, inside and after each transaction and immediately before provider invocation. If durability changes after a provider call, keep the attempt unknown and do not replay. SQLite documented configuration is not a guarantee against hardware failure or external database replacement. See https://www.sqlite.org/pragma.html#pragma_synchronous and https://www.sqlite.org/pragma.html#pragma_journal_mode.
