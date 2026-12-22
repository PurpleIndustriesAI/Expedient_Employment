# Employer directory

[Browse the employer directory](Index.html) or open the [JSON snapshot](Employer_Routes.json) and [CSV export](Companies.csv). There are 27 official career indexes plus the Qdrant company information page. The Qdrant page is not a listings feed. Every row is a company discovery lead. Vacancy status, eligibility and application status are unknown. The snapshot is not a report of current openings.

## Use it

1. Choose the employer category and open the official page yourself.
2. Find the exact posting. Verify employer, role ID, location, work arrangement, compensation, work authorization, employment type and current availability. Where relevant, keep the staffing employer separate from the client.
3. Save the exact posting only through the normal, separate review flow after verification. A generic careers index does not belong in the job extractor or applicant ledger.
4. If the official page is unavailable or incomplete, retain the lead as unknown. Do not invent a title, pay band or submission receipt.

## Verification

This directory opens as a static HTML page. No Python, account, local server or installation is needed to browse it. Python 3.10 or newer can verify the checked in exports from the repository root:

```text
python -B docs/Career_Directory/Career_Directory_Check.py
python -B -m unittest discover -s tests -p test_career_directory_static.py
```

The checker simulates no employer browsing and makes no requests. It verifies the curated row schema, literal route pins and deterministic exports. New official routes must be reviewed at their exact official source, then added with the separately reviewed pins and restored exports. A clean checker result is not independent confirmation of a current job. Spreadsheet application behavior is outside the text check.

**Scope limits:** No provider, browser driver, live import, scheduling, applicant data, job storage, contact, application, pay prediction or external action. Company names are identifying labels only. This page contains no privately held discovery sources or individual opportunities.

**Source and model:** Astra 6.2 prepared the static source from reviewed first party employer pages. The implementation reuses the reviewed V2 CSV admission check without rewriting values. Independent review of this integrated projection precedes any publication.

[LLM wiki](Wiki.md) · [Index and links](Index.html) · [Catalog and tags](Catalog.json) · [Obsidian mind map](Mind_Map.canvas) · [Qwen 4 35B guide](Qwen4_35B.md)
