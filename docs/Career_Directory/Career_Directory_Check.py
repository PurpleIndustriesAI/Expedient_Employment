"""Astra 6.2. Read only checks for curated official employer links."""
import csv
from datetime import date
from html import escape
import io
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
LIMIT = 64 * 1024
SCHEMA = "expedient_employer_routes.v1"
CATEGORIES = {
    "applied_ai": "Applied AI",
    "creative_design": "Creative design",
    "data_platforms": "Data platforms",
    "developer_tools": "Developer tools",
    "large_platforms": "Large platforms",
    "security_cloud": "Security and cloud",
    "voice_ai": "Voice AI",
}
UNKNOWN = ("vacancy_status", "eligibility", "application_status")
FIELDS = {"id", "company", "kind", "category", "tags", "url", "source_kind", *UNKNOWN}
TAG = re.compile(r"[a-z][a-z0-9_]{0,31}\Z")
APPROVED = {
    'adobe': ('Adobe', 'creative_design', 'https://www.adobe.com/careers.html', 'employer_careers'),
    'airbnb': ('Airbnb', 'large_platforms', 'https://careers.airbnb.com/positions/', 'employer_careers'),
    'anthropic': ('Anthropic', 'applied_ai', 'https://www.anthropic.com/careers', 'employer_careers'),
    'apple': ('Apple', 'large_platforms', 'https://jobs.apple.com/en-us/search', 'employer_careers'),
    'assemblyai': ('AssemblyAI', 'voice_ai', 'https://www.assemblyai.com/careers', 'employer_careers'),
    'c3_ai': ('C3 AI', 'applied_ai', 'https://c3.ai/careers', 'employer_careers'),
    'cloudflare': ('Cloudflare', 'security_cloud', 'https://www.cloudflare.com/careers/', 'employer_careers'),
    'cresta': ('Cresta', 'voice_ai', 'https://cresta.com/careers', 'employer_careers'),
    'deepgram': ('Deepgram', 'voice_ai', 'https://deepgram.com/careers', 'employer_careers'),
    'elevenlabs': ('ElevenLabs', 'voice_ai', 'https://elevenlabs.io/careers/positions', 'employer_careers'),
    'gitlab': ('GitLab', 'security_cloud', 'https://about.gitlab.com/jobs/', 'employer_careers'),
    'google': ('Google', 'large_platforms', 'https://www.google.com/about/careers/applications/jobs/results/', 'employer_careers'),
    'harvey': ('Harvey', 'applied_ai', 'https://www.harvey.ai/careers', 'employer_careers'),
    'hashicorp': ('HashiCorp', 'security_cloud', 'https://www.hashicorp.com/en/careers', 'employer_careers'),
    'hiddenlayer': ('HiddenLayer', 'security_cloud', 'https://www.hiddenlayer.com/careers', 'employer_careers'),
    'lightning_ai': ('Lightning AI', 'developer_tools', 'https://lightning.ai/careers', 'employer_careers'),
    'microsoft': ('Microsoft', 'large_platforms', 'https://careers.microsoft.com/v2/global/en/home.html', 'employer_careers'),
    'n8n': ('n8n', 'developer_tools', 'https://n8n.io/careers/', 'employer_careers'),
    'openai': ('OpenAI', 'applied_ai', 'https://openai.com/careers/search/', 'employer_careers'),
    'openrouter': ('OpenRouter', 'developer_tools', 'https://openrouter.ai/careers', 'employer_careers'),
    'pinterest': ('Pinterest', 'creative_design', 'https://www.pinterestcareers.com/candidate-hub/', 'employer_careers'),
    'prolific': ('Prolific', 'data_platforms', 'https://www.prolific.com/careers', 'employer_careers'),
    'qdrant': ('Qdrant', 'data_platforms', 'https://qdrant.tech/about-us/', 'company_information'),
    'runpod': ('Runpod', 'developer_tools', 'https://www.runpod.io/careers', 'employer_careers'),
    'salesforce': ('Salesforce', 'large_platforms', 'https://www.salesforce.com/company/careers/', 'employer_careers'),
    'smarterdx': ('SmarterDx', 'applied_ai', 'https://www.smarterdx.com/careers', 'employer_careers'),
    'sourcegraph': ('Sourcegraph', 'developer_tools', 'https://sourcegraph.com/jobs', 'employer_careers'),
    'supabase': ('Supabase', 'data_platforms', 'https://supabase.com/careers', 'employer_careers'),
}

# Exact prior V2 spreadsheet guard. Reject, never rewrite.
def csv_display_value(value):
    if type(value) is not str:
        raise ValueError("invalid_csv_display_cell")
    if any(unicodedata.category(ch) in {"Cc", "Cf", "Zl", "Zp", "Cs"} for ch in value):
        raise ValueError("unsafe_csv_control")
    canonical = unicodedata.normalize("NFKC", value).lstrip()
    if canonical.startswith(("=", "+", "-", "@")):
        raise ValueError("unsafe_csv_formula_prefix")
    return value


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def load_snapshot(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= LIMIT:
        raise ValueError("invalid_snapshot_size")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    except (UnicodeError, json.JSONDecodeError):
        raise ValueError("invalid_snapshot_encoding") from None


def validate(document, today):
    if type(document) is not dict or set(document) != {"schema", "snapshot_date", "model_author", "records"}:
        raise ValueError("invalid_snapshot_fields")
    if document["schema"] != SCHEMA or document["model_author"] != "Astra 6.2":
        raise ValueError("invalid_snapshot_header")
    checked = document["snapshot_date"]
    if not isinstance(checked, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", checked):
        raise ValueError("invalid_snapshot_date")
    try:
        stamped = date.fromisoformat(checked)
    except ValueError:
        raise ValueError("invalid_snapshot_date") from None
    if stamped > today:
        raise ValueError("future_snapshot")
    records = document["records"]
    if type(records) is not list or len(records) != len(APPROVED):
        raise ValueError("invalid_route_count")
    seen = []
    for row in records:
        if type(row) is not dict or set(row) != FIELDS or type(row["id"]) is not str:
            raise ValueError("invalid_route_fields")
        item = row["id"]
        if item in seen or item not in APPROVED:
            raise ValueError("unapproved_or_duplicate_route")
        seen.append(item)
        if row["kind"] != "company_lead" or any(row[k] != "unknown" for k in UNKNOWN):
            raise ValueError("company_lead_only")
        key = (row["company"], row["category"], row["url"], row["source_kind"])
        if key != APPROVED[item]:
            raise ValueError("route_pin_mismatch")
        url = row["url"]
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.netloc != parsed.hostname or not parsed.path
                or parsed.query or parsed.fragment or any(c in url for c in "\\%")
                or any(ord(c) < 33 or ord(c) > 126 for c in url)):
            raise ValueError("invalid_official_url")
        tags = row["tags"]
        if (type(tags) is not list or not 1 <= len(tags) <= 8
                or any(type(t) is not str or not TAG.fullmatch(t) for t in tags)
                or len(set(tags)) != len(tags)):
            raise ValueError("invalid_tags")
    if seen != sorted(APPROVED):
        raise ValueError("route_order")
    return records


def build_exports(document, today):
    records = validate(document, today)
    buffer = io.StringIO(newline="")
    columns = ("id", "company", "kind", "category", "tags", "url", "source_kind", *UNKNOWN)
    writer = csv.DictWriter(buffer, columns, lineterminator="\n")
    writer.writeheader()
    for row in records:
        cells = {**row, "tags": " ".join(row["tags"])}
        writer.writerow({k: csv_display_value(cells[k]) for k in columns})

    lines = [
        '<!doctype html>', '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">""",
        '<title>Employer directory | Expedient Employment</title>',
        '<style>body{font:1rem/1.6 system-ui,sans-serif;max-width:64rem;margin:auto;padding:1.25rem;background:#fff;color:#212136}a{color:#40266f}a:focus-visible{outline:3px solid #34225b;outline-offset:3px}nav ul{display:flex;flex-wrap:wrap;gap:.4rem 1.65rem}section{margin:1.7rem 0}li{overflow-wrap:anywhere}.note{border-inline-start:4px solid #614193;padding:.45rem .8rem;background:#f5f0fa}</style>',
        '</head><body><header><h1>Employer directory</h1>',
        '<p>Browse 27 official career indexes and one company information page.</p>',
        '<p class="note">Company leads only. Vacancy, eligibility, pay and application status remain unknown. Review the exact role on the official page.</p>',
        f'<p>Source snapshot: {escape(document["snapshot_date"])}. Model: Astra 6.2.</p>',
        '<nav aria-label="Categories"><ul>',
    ]
    for cat, label in CATEGORIES.items():
        lines.append(f'<li><a href="#{escape(cat)}">{escape(label)}</a></li>')
    lines.extend([
        '</ul></nav><nav aria-label="Reference"><a href="README.md">Guide</a> '
        '<a href="Employer_Routes.json">JSON</a> <a href="Companies.csv">CSV</a> '
        '<a href="Wiki.md">Wiki</a> <a href="Mind_Map.canvas">Mind map</a></nav></header><main>',
    ])
    for category, label in CATEGORIES.items():
        lines.append(f'<section id="{escape(category)}"><h2>{escape(label)}</h2><ul>')
        for row in records:
            if row["category"] != category:
                continue
            action = "Company information only" if row["source_kind"] == "company_information" else "Official careers"
            company = escape(row["company"])
            tags = escape(", ".join(tag.replace("_", " ") for tag in row["tags"]))
            lines.append(f'<li><strong>{company}</strong>: <a rel="noreferrer noopener" href="{escape(row["url"], quote=True)}">{action} for {company}</a>. {tags}.</li>')
        lines.append('</ul></section>')
    lines.append('</main></body></html>')
    return {"Companies.csv": buffer.getvalue().encode(), "Index.html": ("\n".join(lines) + "\n").encode()}


def check():
    with (ROOT / "Employer_Routes.json").open("rb") as stream:
        document = load_snapshot(stream.read(LIMIT + 1))
    generated = build_exports(document, date.today())
    if any((ROOT / name).read_bytes() != body for name, body in generated.items()):
        raise ValueError("generated_export_drift")
    return len(document["records"]), len(generated)


if __name__ == "__main__":
    try:
        records, exports = check()
    except OSError:
        raise SystemExit("Employer directory: required source or export unavailable.") from None
    except ValueError:
        raise SystemExit("Employer directory: reviewed snapshot or export differs.") from None
    print(f"Verified {records} official employer links and {exports} local exports.")
