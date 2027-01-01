# Expedient Employment

[![Python](https://img.shields.io/badge/python-3.10%2B-15324a)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-cc8b19)](LICENSE)

Expedient Employment is a job research, ranking, application drafting, and automation workspace with configurable AI provider connectivity. It combines a deterministic recruiting pipeline with a durable tool using assistant, repeatable web workflows, and scheduled background runs.

The application prepares work for the user. It never submits an application, sends an employer facing message, solves a challenge, or conceals automated traffic without an explicit action specific approval path.

## Table of contents

* [Applicant voice and writing standards](docs/AUTHOR_PERSPECTIVE.md)

* [What is included](#what-is-included)
* [Official employer directory](#official-employer-directory)
* [Safety model](#safety-model)
* [Windows install](#windows-install)
* [Release readiness](#release-readiness)
* [Run from source](#run-from-source)
* [Useful commands](#useful-commands)
* [Architecture](#architecture)
* [Source and licenses](#source-and-licenses)
* [Responsible use](#responsible-use)
* [Existing local preparation swarm and benchmark suite](#existing-local-preparation-swarm-and-benchmark-suite)
* [Default preparation swarm](#default-preparation-swarm)
* [Benchmark events](#benchmark-events)
* [Candidate field intake](#candidate-field-intake)
* [Feature parity and requirement evidence](#feature-parity-and-requirement-evidence)
* [Applicant voice and prose quality](#applicant-voice-and-prose-quality)

## What is included

- **Recruiting pipeline:** discovers, validates, deduplicates, verifies, scores, and ranks roles with explainable evidence.
- **Application workspace:** records lifecycle state, outcomes, notes, evidence, packets, and undoable user decisions.
- **Connection assistant:** supports provider and model selection, durable transcripts, queued and editable messages, retries, local image context, and tool calls.
- **Agent tool broker:** exposes JSON schema tools through typed policy classes, bounded execution, cancellation, output caps, content free audit events, and exact approval digests.
- **only-cli integration:** gives the assistant implemented read and navigation tools through a pinned MIT runtime, and gives the recruiting pipeline public job discovery and page extraction. Optional fingerprint impersonation is not installed or packaged.
- **Web Workbench:** runs validated DAG workflows with dry run previews, bounded retries, resumable state, cancellation, circuit controls, interpolation, and structured results.
- **Automations:** stores interval or daily schedules, leases due work safely, coalesces missed runs, records history, and can install a hidden per user Windows wake task.
- **Application drafts:** creates local draft packets only. Employer facing execution is not registered as a tool.
- **Control Anything surface:** centralizes provider readiness, tools, workflows, schedules, jobs, application state, and service health in one desktop application.

## Official employer directory

Browse the [static employer directory](docs/Career_Directory/Index.html) and the [guide](docs/Career_Directory/README.md). It contains 27 official career indexes and one company information page. A company link does not establish a vacancy, eligibility, compensation or an application. This directory is separate from the job intake pipeline and requires no installation.

## Safety model

The app uses these default boundaries:

1. Public page reads and local writes can run automatically within their configured limits.
2. External drafts can be prepared automatically but remain local.
3. External actions require a digest bound to the exact tool call and arguments.
4. Scheduled workflows reject external action tools entirely.
5. Access challenges, login walls, and bot checks stop automation and request visible user handoff.
6. There is no CAPTCHA bypass, fingerprint spoofing, credential replay, stealth timing, or concealed form submission.

See [docs/SECURITY.md](docs/SECURITY.md) for the threat model and [docs/AUTOMATION.md](docs/AUTOMATION.md) for workflow policy.

## Windows install

**Native installer pending:** the prior Python wheel was independently qualified; this source checkpoint is not a current desktop installer. A current Windows desktop installer remains pending dependency security review, signed packaging and native acceptance. The following filenames refer to the historical release, not a current installer:


- `ExpedientEmployment-Setup-2.0.0.exe`, a per user installer.
- `ExpedientEmployment-portable-2.0.0.zip`, a portable archive.

The installer places the application under the current user's local programs directory and creates a Start Menu shortcut. It does not require administrator rights.

## Release readiness

The Windows packaging instructions below describe the existing build path, not a verified current release. macOS, Linux, Android and iOS/iPadOS packages require native build, installation, functional and security validation before publication. Run builds and verification directly on authorized development hosts, without GitHub Actions.

## Run from source

Requirements:

- Python 3.10 or newer
- Node.js 20 or newer
- PowerShell on Windows
- Docker only for the optional Resume-Matcher service

```powershell
pip install -e .
npm install
npm --prefix gui ci
npm --prefix gui run only-cli:install
.\run.ps1 doctor
npm --prefix gui run electron:dev
```

The assistant can use a loopback OpenAI compatible provider or an HTTPS provider configured by environment variable. Credentials stay in the main process service environment and are never sent to the renderer.

### Installed FreeChain assistant

A locally configured FreeChain provider can use `http://127.0.0.1:4853/v1` with bearer authentication. The desktop first loads an encrypted record, then imports in order from the process `FREECHAIN_ACCESS_KEY`, an explicitly configured environment file, and the allowlisted per user FreeChain environment file. No credential value is shown in the interface or stored in the repository.

Electron `safeStorage` protects the saved record for the current Windows user, and Electron user data contains ciphertext only. Plaintext is limited to Electron main process memory and the owned Python control child environment. Importing again replaces the saved record only after protected persistence succeeds. Clear reports success only when deletion succeeds or no record remains, and a successful change restarts only the owned control service.

Before another person uses the same Windows account, clear the saved key. The Assistant reports credential missing, service unreachable, authentication failed, invalid model response, or ready with a real model count. It does not invent an `auto` model when recovery is required. See [docs/ASSISTANT.md](docs/ASSISTANT.md) for recovery steps and verification limits.

## Useful commands

```powershell
# Deterministic offline demo
.\run.ps1 demo

# Full Python suite
python -m unittest discover -s tests

# Recruiting scale acceptance run
python -m job_pipeline.recruiting_acceptance --output reports/recruiting_acceptance.json

# Renderer tests, lint, and production build
npm --prefix gui test
npm --prefix gui run lint
npm --prefix gui run build

# Electron boundary tests
node --test gui/electron/*.test.cjs

# Build Windows installer and portable archive
powershell -NoProfile -File packaging/build-windows.ps1
```

The recruiting acceptance suite is synthetic and offline. It produces hundreds of eligible recruiting records across multiple seeded trials, verifies ranking precision, and asserts that bounded output contains no contact shaped data.

## Architecture

```text
Electron renderer
    -> context isolated preload with fixed IPC methods
    -> Electron main process
    -> authenticated loopback control service
    -> assistant, broker, workflows, scheduler, pipeline, only-cli
    -> local SQLite and content addressed attachment storage
```

The renderer never receives the control service bearer token. Webviews are restricted to approved job board identity surfaces or the two fixed loopback service ports. Permissions and popups are denied by default.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/ASSISTANT.md](docs/ASSISTANT.md), and [docs/APP_REFERENCE.md](docs/APP_REFERENCE.md) for implementation detail.

## Source and licenses

All original Expedient Employment source is MIT licensed. MIT source from [adeluna1/ai-job-search-pipeline](https://github.com/adeluna1/ai-job-search-pipeline) and [only-cli](https://github.com/only-cli/oc) is integrated at reviewed revisions recorded in [docs/PROVENANCE.md](docs/PROVENANCE.md).

No Wigolo or Maxun source, tests, schemas, prompts, assets, or internal implementation structure is copied. Comparable product behaviors were implemented independently in original MIT modules from public product requirements.

Third party packages keep their own licenses. Optional AGPL software is a separate user installed process and is not part of the MIT installer payload. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Responsible use

- Read only pages you are authorized to access and respect site terms and reasonable request rates.
- Use visible browser handoff for login and challenge completion.
- Review every application packet for truthfulness, eligibility, salary, location, and freshness.
- Keep employer facing actions under human approval.

MIT License. See [LICENSE](LICENSE).

## Existing local preparation swarm and benchmark suite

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

## Benchmark events
See [stage benchmark schema](docs/BENCHMARKS.md), [benchmark knowledge map](docs/BENCHMARK_MAP.md), and [fictional examples](docs/BENCHMARK_EXAMPLES.json). The source separates live, mock and source records and validates exact deduplication. No live instrumentation or submission is added.

A2 benchmark accounting separates model/tool revisions and exact unique receipt custody. A distinct canonical discovery tally requires explicit live source observations and verified ledger proof; attempt counts cannot be reported as new jobs.

## Candidate field intake
Use the [candidate intake catalog](docs/Candidate_Intake_A1/CATALOG.json), [field workflow](docs/Candidate_Intake_A1/INDEX_WIKI.md), [mind map](docs/Candidate_Intake_A1/MINDMAP.md), and [Qwen procedure](docs/Candidate_Intake_A1/QWEN.md). The A2 intake module resolves verified field evidence and provides a single required question batch. The A3 benchmark module records separate stage receipts. Both are source only modules; no protected portal adapter is enabled. See the [combined operating procedure](docs/QWEN.md#combined-candidate-intake-and-benchmark-workflow).

User supplied profile and search files are ignored local files; blank examples ship instead. The optional Agent Web Browser provider requires a separately admitted compatible installation. Existing source assets are regenerated from the included icon generator before platform packaging.

## Feature parity and requirement evidence

See the [functional parity and packaging plan](docs/FEATURE_PARITY.md). The local requirement audit separates mandatory and preferred evidence, identifies missing or conflicting records, and never claims employer acceptance or grants submission authority. Its fictional example is runnable using the public CLI.

The optional benefits directory is an Oregon regional example with officially sourced public program contacts, separate from your blank personal profile. No location is inferred and it is not a nationwide program directory. See [regional benefits provenance](docs/REGIONAL_BENEFITS.md). Native GUI packaging and actual protected provider acceptance remain separate from source and wheel qualification.

## Applicant voice and prose quality

Write the profile, cover letter and personal narrative in my first person voice. Use concise action verbs and implied first person in resume bullets. State what I actually did, the context and verified results. Avoid narrator phrases such as 'the owner reported' or 'the candidate said'. Keep provenance, evidence confidence, review notes and optional gaps in the private review record rather than the outward narrative.

Use no discretionary hyphens, en dashes or em dashes in authored prose. Prefer natural wording, commas, complete sentences and date ranges written with 'to'. Preserve exact official names, identifiers, contact details, URLs, code, quoted text and required disclosures. Never change an exact job requirement or source fact to satisfy style. Review unfamiliar compounds rather than silently changing their meaning.

Present verified education, coursework, training and credentials affirmatively. Do not invent a degree or completion status. Leave unnecessary deficit commentary out of optional resume narrative; answer required application questions and material eligibility disclosures accurately and completely. Review unresolved statements before release. Read [AI Prose](https://github.com/PurpleIndustriesAI/AI_Prose) for the canonical writing standards.

[Applicant voice and writing standards](docs/AUTHOR_PERSPECTIVE.md).
