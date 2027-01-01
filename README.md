# Expedient Employment

## Default preparation swarm

A local coordinator manages five specialist roles: research, résumé verification, application drafting, portal review and receipt reconciliation. Each role receives an opaque work ID, exact scope and explicit access mode. It runs one admitted stage at a time and records verified evidence or a held result. An uncertain stage stops the workflow without automatic replay. One local journal reserves each canonical job against duplicate preparation.

Run the fictional planner: `python -B -m expedient_swarm`.

Run the offline tests: `python -B -m unittest discover -s tests -q`.

The planner works without a provider. To execute a stage, an integration must mount a trusted role port with an actual current owner admission check and evidence readback. The coordinator has no submission, message sending, browser input, credential or account access operation. Portal review is read only. Drafts are local. The receipt role can record evidence of an independently authorized action; it does not perform that action. No live application has been submitted by this candidate.

The journal is local SQLite. It confirms a claim before invoking a role, preserves uncertain work across ordinary reopen, and does not retry a held effect. It is not a protected issuer, durable antirollback system or process containment mechanism. Never use a model's self reported success as a receipt.

See [role catalog](docs/CATALOG.json), [knowledge map](docs/WIKI.md), and [Qwen guide](docs/QWEN.md).

Source author: Astra, OpenAI assistant; exact served model variant unavailable.

A2: dedicated local SQLite journal admits only the exact schema and no triggers, attached databases or temporary objects. Claim and settlement require exactly one expected affected row, full scoped before and after readback, transaction commit and postcommit readback. Unexpected schema or uncertain effect holds; a late trigger after one provider call leaves the claim unknown. Do not retry, migrate or repair unknown state automatically. This is ordinary local custody, not protection against arbitrary external database replacement.

A3: inspect and pin the exact main SQLite durability profile on the owned journal connection. Disk rollback journal modes DELETE, TRUNCATE, PERSIST or WAL require FULL or EXTRA synchronization. OFF, NORMAL, MEMORY, unsupported or changed settings hold without silent reset. Check before, inside and after each transaction and immediately before provider invocation. If durability changes after a provider call, keep the attempt unknown and do not replay. SQLite documented configuration is not a guarantee against hardware failure or external database replacement. See https://www.sqlite.org/pragma.html#pragma_synchronous and https://www.sqlite.org/pragma.html#pragma_journal_mode.
