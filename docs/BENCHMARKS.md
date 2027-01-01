# Job workflow benchmark schema
Astra source author; exact served model variant unavailable.

This schema records each completed attempt at a stage. It is a validator and aggregate reporter, not an executor, issuer, tool mount, or evidence verifier. Record one event per stage attempt. Reuse the same run only when comparing the same custody chain; assign a new run for another model, host, execution class, or benchmark. A conflicting duplicate holds instead of replacing the existing record.

## Stage and evidence map

| Stage | Expected result | Access |
| --- | --- | --- |
| discover | postings found | public read |
| research | source verified | public read |
| duplicate_check | duplicate state verified | local read |
| role_route | roles planned | local read |
| employer_context | employer context verified | public read |
| adjacent_evidence | adjacent evidence verified | local read |
| rank | rank evidence verified | local read |
| match_screen | fit evidence verified | local read |
| resume_verify | resume verified | local read |
| application_draft | draft prepared | local write |
| ats_validate | ATS readback | local read |
| visual_validate | visual readback | local read |
| portal_review | portal reviewed | public read |
| approval_check | authorization verified | receipt read |
| application_submit | submission issued | owner action |
| receipt_reconcile | receipt observed | receipt read |
| ledger_update | ledger readback | local write |

Measure each stage with monotonic nanosecond duration and actual tool invocation count, plus UTC start/end. Include source revision, model reference if independently verified, tool class and optional immutable tool reference, expected versus observed result, failure code and separate evidence/receipt. Unknown model identity stays unknown. Do not infer an exact served model from a UI label.

The three execution classes are live, mock and source. Live must specify connector, native or local route, with public technical or private operational scope. Mock and source are fictional fixture and source scope respectively. Never combine these lanes when reporting performance. A source test passing application submit semantics is not a live submission.

A live private operational or local write pass needs verified admission. An actual submission pass requires a private operational scope, current exact owner action admission and distinct independent receipt/evidence references. Unknown effects hold without replay. Record a blocked or unavailable stage with zero actual calls when no call is dispatched. A known duplicate remains a held or skipped decision, not a new application.

Opaque references are locally minted random or keyed digests, not raw names, contact data, job URLs, applicant content, credentials, or unsalted hashes of private identifiers. Actual operational records and evidence stay inside the authorized private ledger. The public repository contains only source, definitions and fictional examples. Do not authorize publication merely because an event passes validation or aggregate output omits its references.

Use the actual provider and evidence readback for live events. The validator checks structure, not truth or provenance; verify source, current admission, exact tool effects and receipt independently before recording. Neither this module nor its fixture grants approval. No event persistence, deployment, or application execution is implemented in this source checkpoint.

## Employer context and truthful adjacent experience

Preserve mandatory role qualifications and independently verify relevant employer business context. Include documented adjacent experience only when genuinely useful to the employer, tied to the applicant's authorized evidence, and distinguish direct qualifications from transferable experience. A fictional cloud company facilities role might benefit from a documented cloud automation project, but this does not replace a required license, electrical experience, or facility duty. Never invent the project, business relationship, metric, employer endorsement, or qualification. Record evidence and relevance privately; exclude unverifiable claims. Benchmark employer_context, adjacent_evidence, rank, ATS and visual readback as separate stages, then require normal owner admission and actual receipt. Public examples are fictional stage events, not employer or applicant claims.

## Qwen 4 35B procedure
1. Read exact stage, target, authorization, run and attempt. Use the configured immutable proof reference; never invent an ID or successful result.
2. Capture UTC start and monotonic timer before a real step. Count actual tool calls, not planned ones.
3. Execute only the approved existing tool and exact mode; inspect observed result and independently validate evidence.
4. Build and validate one event, then commit it through the authorized existing ledger writer. Read back the exact event ID and bytes. If the writer or readback is unavailable, retain the pending evidence privately, not a fabricated completion.
5. Use the same stage and new run for another benchmark. For the same attempt, exact duplicate is idempotent; conflict or uncertain effect holds. No blind resubmission.

See the catalog, wiki, fictional JSON, and tests. Run `python -B -m unittest discover -s tests -q`.

## A2 accounting custody
Attempt summary groups exact verified model and tool references separately by deterministic opaque group fingerprints; unknown identity remains unknown. The count is attempts, never a count of newly discovered positions.

Each distinct event owns one receipt observation reference. Do not reuse an effect receipt across distinct events, jobs, runs or benchmark lanes. Reconciliation may read the original effect receipt as evidence, but its independent observation receipt is new. Approval and effect evidence/receipt identifiers must differ. One exact live submission grant cannot be reused across distinct dispatched or uncertain submission attempts. Exact duplicate events remain idempotent; conflicting claims hold.

Use `discovery_tally(events, observations, run_ref)` separately for a single actual discovery run. Every observation binds one opaque canonical job to a verified live discovery pass, its original source observation reference and an independently classified ledger result. A new or rediscovered label requires an actual live duplicate check pass for the same canonical job and run with verified authorization and evidence. When ledger proof is unavailable, classify unknown instead of new. Exact repeated observations and repeat discovery attempts count one canonical job. Conflicting known classifications count unknown and increment the conflict count; a later verified consistent result can resolve an earlier unknown. One observation proof cannot be assigned to multiple canonical jobs. This is a structural custody contract, not a verifier of the underlying source or ledger classification. An empty tally without source observations is not proof of zero available jobs.

Qwen: preserve exact receipt evidence, use distinct approval and effect references, group actual model versions separately, and never equate repeated attempts with net new opportunities. Keep source observations and verified ledger evidence private. The public examples remain fictional; no actual job tally is asserted.

A3 reconciliation receipt: a receipt_reconcile pass must use an independent observation receipt distinct from its own original effect evidence. The original submission receipt from a prior event may be read as evidence; retain a different observation receipt for the reconciliation, and exact duplicate events remain idempotent.
