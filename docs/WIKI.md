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

Benchmark stage index: [benchmark schema](BENCHMARKS.md) and [knowledge map](BENCHMARK_MAP.md). Split live, mock and source lanes; exact same stage attempt deduplicates, conflicts hold. Fictional examples only in public source.

A2 benchmark accounting: model/tool identity grouping, cross-event receipt and approval custody, and separate canonical discovery tally. Source observation plus same-run ledger proof is required for known new or rediscovery; unavailable/conflicting ledger state is unknown.

## Combined source checkpoint
Candidate intake A2: [typed fields, freshness, proof custody and correction graph](Candidate_Intake_A1/INDEX_WIKI.md). Benchmark A3: [stage accounting and distinct receipt evidence](BENCHMARKS.md). The [combined Qwen procedure](QWEN.md#combined-candidate-intake-and-benchmark-workflow) ties these source concepts together without enabling any live provider or portal operation. The modules retain their independent source tests and exact input boundaries.

## Full desktop and CLI application

See [Public App Qualification](Public_App_Qualification.md) for source, capabilities, local data boundary and native gate.

## Feature parity A3

See [[FEATURE_PARITY]] and [[REGIONAL_BENEFITS]] for explicit requirement evidence, optional regional public information and native dependency qualification. The requirement audit is a local review aid, not a submission authority or employer decision. The source checkpoint retains its prior dependency lock during separate advisory remediation.
