# Secure integration release plan

Date: December 5, 2026. Status: review only. Do not deploy this branch automatically.

## Architecture

Resume Lab owns document layouts, localized resume and cover letter generation, the evidence interview, and internal ATS assessment. Expedient Employment owns authorized job discovery, freshness and compensation verification, application lifecycle, and approval records. Command Core coordinates bounded typed tools. Do not merge their data stores or grant broad cross service access. Keep personal applicant records outside Git.

## Upstream candidates

* Reactive Resume: https://github.com/reactive-resume/reactive-resume . Evaluate MIT editor and template patterns at a pinned revision.
* RenderCV: https://github.com/rendercv/rendercv . Evaluate structured technical document rendering.
* Typst: https://github.com/typst/typst . Evaluate isolated rendering and font coverage.
* JSON Resume: https://github.com/jsonresume/jsonresume.org . Evaluate schema portability, preserve private evidence IDs separately.
* OpenResume: https://github.com/xitanggg/open-resume . Evaluate as a separate parser benchmark; AGPL obligations require review.
* Awesome CV: https://github.com/posquit0/Awesome-CV . Evaluate LaTeX layout ideas and verify license obligations at the selected revision.

No external code imported by this review. Pin exact upstream revisions, review licenses and dependencies, record notices, compare synthetic fixtures, and require explicit approval before copying or activating any component. Turnitout proprietary code and external service remain disabled. Use the original local humanizer for clarity only. Preserve provenance and meaningful script controls. Do not optimize for detector evasion.

## Integration contract

Use version 1 request envelopes with a validated requestId, allowlisted operation and object payload. Discover operations before invoking them. Do not silently fall back to older semantics. The current remote Resume Lab baseline is 0.4.1, while the locally supplied release is 0.5.0. Import the newer release by reviewed merge, not wholesale replacement. Preserve existing Rust acceleration, CLI harness, tests, licenses and integration adapters. Add localized-draft only after both sides implement and test that operation. Reject arbitrary commands, paths supplied by untrusted requests, unexpected response identity, or side effects. Only administrator configured, reviewed local executable and source paths may be used. Strip inherited service credentials and Node injection settings; enforce timeouts, OS resource restrictions and no network on isolated workers. Do not call model providers or remote humanizers without approval. An application score is not a commercial ATS result.

## Private deployment plan

Choose an isolated owner only staging hostname, resume.violetrelay.com or ats.purpleindustries.us, after checking existing DNS and ownership. Use the existing static asset configuration first. Deploy only reviewed public assets through a manual direct deployment, not GitHub Actions. Configure Cloudflare Access with an explicit identity allowlist and MFA. Disable or independently protect alternative Worker, Pages, preview and version URLs. Check automatic deployment settings before pushing a deployment branch. Test unauthorized users, approved users, logout, alternate hostnames, response headers, and no applicant data in requests or logs. Do not expose the local Expedient API, SQLite, model service or Node bridge to the internet. A future private backend needs authentication, resource authorization, tenant isolation, secure secret storage, retention, deletion, audit metadata, rate limits, private storage, SSRF protection and an incident plan. Never enter real data before all staging gates pass.

Cloudflare references: https://developers.cloudflare.com/pages/platform/known-issues/ and https://developers.cloudflare.com/pages/configuration/preview-deployments/ . For a private copy use an independent private repository, not a public fork: https://docs.github.com/en/repositories/creating-and-managing-repositories/duplicating-a-repository . Create an empty private repository, audit the exact outgoing commits for secrets and personal data, then push only the reviewed branch. Do not mirror all historical refs without approval and inspection. Preserve original attribution and license notices.

## Release verification

Run direct tests on Windows, Linux and macOS where supported. Inspect the entire changed source and exact outgoing commit range, dependencies and licenses. Use synthetic inputs, including Chinese, Japanese, Korean, French, German, Vietnamese, Thai, and Traditional Chinese. Check actual Word and PDF text extraction, glyphs, layout, light and dark text parity, mandatory qualifications, evidence integrity, and final human approval. Re-run ATS assessment after editing and rendering. Do not claim native review, production deployment, commercial ATS tests, full security, or a test pass unless actually performed. No applicant uploads, employer submission, or account changes during integration testing.

Resume Lab: npm test; python -m unittest discover -s tests -p "*_test.py" when present. Expedient: python -m unittest discover -s tests; run locked renderer tests, lint and build on an authorized isolated host; run optional Rust parity checks where available. Do not install optional control plane tools until their known dependency advisories are reviewed. See existing security documentation for details.

Record the exact tested commit, commands, results, tool versions, remaining risks and rollback ref. A review branch is not an approved release. Never use GitHub Actions.

## Private snapshot boundary

This existing private repository is an older baseline. The public integration bridge was not found at its expected path here. This commit adds a plan only; it does not install or activate the newer bridge or create a new private fork.
