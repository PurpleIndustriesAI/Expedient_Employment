# Candidate field intake
Astra source author; exact served model unavailable. Generic source and fictional examples only.

Employer portals frequently collect legal name, address, phone, email, education, eligibility and attachments, plus custom questions and optional demographic selections. Official generic documentation:
* [USAJOBS profile and application process](https://help.usajobs.gov/get-started)
* [USAJOBS documents and required evidence](https://help.usajobs.gov/faq/application/documents)
* [Greenhouse custom job application questions](https://support.greenhouse.io/hc/en-us/articles/360025222851-Add-a-custom-application-question-to-a-job-post)
* [Greenhouse demographic collection options](https://support.greenhouse.io/hc/en-us/articles/8292714720667-Collect-candidate-demographic-data)
These references establish general portal patterns, not any specific applicant or employer answer.

## Field catalog
See CATALOG.json for exact typed fields, allowed sources, profile versus application scope, maximum freshness and voluntary status.

Contact: legal first, middle and last name, street, city, region, postal code, phone and type, alternate phone and type, email and type, professional link. Values are opaque local vault references, never actual contact strings in benchmark logs or public code.

Education and experience: highest completed level and documented details, relevant license or credential, dated years and role evidence. No invented educational status, credentials, employer claim or mandatory years. Relevant adjacent experience is separately verified and never replaces a mandatory qualification.

Attestations: work authorization, age threshold, sponsorship, travel, shifts, onsite duties, physical job duties, pay basis and retention consent. Use current explicit owner confirmation for the exact question meaning and jurisdiction or employer role terms. Do not infer sensitive or medical facts, immigration status, sponsorship or age from a résumé. Physical duties are job requirement acceptance, not a health history.

Voluntary selections: gender, race or ethnicity, veteran and disability. This module does not encode actual traits. An explicit current preference to decline may resolve only when the actual form exposes that exact decline option. Otherwise leave optional unanswered or ask the owner if the form requires an answer. No inferred trait, blanket fabricated preference or forced choice.

Attachment: one exact locally verified, owner approved packet tied to current application and context; file bytes and names remain in the protected artifact store. Generic attachments can use that mechanism; no real document upload is implemented.

## Provenance and conflicts
Each observed question has its own opaque reference, canonical field, intended application scope, exact meaning context, required status and actual option set reference. The context binds question polarity, geographic/legal scope, employer role, license type, currency, pay period, travel percentages, shift and physical duties; do not reuse evidence across nonmatching context. Profile evidence is broadly reusable only for approved profile fields. A true upload or portal action needs separate authorization.

Each answer has field, typed value, exact scope/context, source type, verified date, proof reference and an optional explicit prior correction reference. Source types distinguish owner confirmation, verified profile, independently verified résumé and a verified packet. The listed freshness windows are conservative application defaults, not legal requirements. A stale or conflicting value holds; an explicit supported correction supersedes only a matching prior field/scope, with no silently selecting a newer unrelated value. Conflicting option sets hold. Question canonicalization must be verified by the caller from the actual portal; this module does not use an LLM to infer equivalent wording.

Global profile questions with matching meaning are batched once across applications; distinct role scopes stay separate. The output contains one minimal unresolved required batch and all categorized status records. Optional unanswered records never create a required prompt. Only approved local references may be resolved into actual values at a separately authorized destination.

## Save and readback
A profile save button or success banner is not evidence of persisted fields. Complete all required tabs, verify exact authorized destination and values, then read back every answered question and required field through a fresh session or independently verified reload. Verify the exact approved attachment and persisted profile receipt. Individual readback references and overall receipt must be distinct and tied to the same session and scope. Any missing/mismatched value, stale session, unresolved required field, or failed persistence holds without automatic replay. The source verifies supplied receipt shape and custody; it cannot authenticate a live portal or issue an approval. No save, submission, browser control, raw applicant data, or live verification is implemented.

## Retrieval
Catalog: CATALOG.json. Mind map: MINDMAP.md. Fictional examples: EXAMPLES.json. Qwen procedures: QWEN.md. Source: candidate_intake.py. Tests: test_candidate_intake.py.

## A2 independent proof custody
A decline option must be a distinct actual option reference, not the option set reference. Source proof and prior correction evidence cannot also serve as a fresh profile session, profile receipt or field observation receipt. All remain separately verified local references.

A correction fork remains conflict even when the active branches assert the same value. An explicit reconciling evidence record can carry `reconciles_refs` with two or more distinct prior proof references and no single `corrects_ref`. It must come from the owner or the separately verified approved packet replacement lane for attachment only, match each prior field, scope and meaning context, have a current nonregressive verified date, and reference the complete conflicting active heads to settle the fork. Missing/cyclic/partial reconciliation holds; independent agreeing evidence without a shared correction ancestor remains valid. No arbitrary branch selection.
