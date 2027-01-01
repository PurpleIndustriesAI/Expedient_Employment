"""Public-benefit program catalog and local, non-submitting application prep packets.

The catalog covers programs reachable from Umatilla, Morrow, Gilliam, and Wheeler
counties in Oregon. Agencies decide eligibility; this module only gathers official
links, contacts, and document checklists so the candidate can apply themselves.
Contact details, hours, and waiting-list status change; each entry records when it
was last checked so the packet tells the reader to confirm by phone.

The form-fill helpers turn a consent-gated household profile into an
approval-gated browser packet that reuses the same BrowserUseRunner safety
machinery as job applications: exact packet-hash approval receipts, domain
scoping, fill-only default, and no submission without a human-approved receipt.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Iterable

from .util import read_json, utc_now, write_json

NEEDS = ("eviction", "housing", "food", "health", "utilities", "income", "childcare", "phone", "legal", "help")
SERVICE_COUNTIES = ("gilliam", "morrow", "umatilla", "wheeler")
CHECKED_ON = "2026-10-19"
CONTACT_CHECKED_ON = "2026-12-31"
DIRECTORY_REGION = "US-OR"


@dataclass(frozen=True)
class Program:
    """One public program with its official application route and checklist."""

    id: str
    name: str
    needs: tuple[str, ...]
    run_by: str
    covers: str
    apply: str
    phones: tuple[str, ...]
    hours: str
    documents: tuple[str, ...]
    cautions: tuple[str, ...] = ()
    counties: tuple[str, ...] = ()
    urgency: int = 3
    checked_on: str = CHECKED_ON
    sources: tuple[str, ...] = field(default_factory=tuple)
    directory_region: str = DIRECTORY_REGION
    contact_checked_on: str = CONTACT_CHECKED_ON

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_ID_DOCS = "Photo ID for every adult in the household"
_INCOME_30 = "Income records for the last 30 days (pay stubs, unemployment, benefit letters)"
_SSN = "Social Security numbers for household members applying"
_LEASE = "Current lease or rental agreement"

PROGRAMS: tuple[Program, ...] = (
    Program(
        id="capeco-eviction",
        name="CAPECO Eviction Prevention (CEPP)",
        needs=("eviction", "housing"),
        run_by="Community Action Program of East Central Oregon",
        covers="Back rent to stop an eviction, paid to the landlord when funds allow.",
        apply="https://form.jotform.com/223254888507162",
        phones=("Pendleton 541-276-1926", "Hermiston 541-289-7755"),
        hours="Mon to Thu 8 a.m. to 5 p.m., Fri 8 a.m. to noon",
        documents=(
            _ID_DOCS, _INCOME_30, _LEASE,
            "Eviction notice and any court summons or notice to appear",
            "Landlord statement (CAPECO can send it to the landlord for you)",
        ),
        cautions=(
            "The online form currently mentions a court date and notice to appear. "
            "If you only have a landlord notice, call and ask about other prevention funds.",
            "Funding is limited and approval is not guaranteed.",
        ),
        counties=SERVICE_COUNTIES,
        urgency=1,
        sources=("https://www.capeco-works.org/cepp.html",),
    ),
    Program(
        id="legal-aid-eviction",
        name="Legal Aid Services of Oregon, Pendleton office",
        needs=("eviction", "legal"),
        run_by="Legal Aid Services of Oregon",
        covers="Free legal advice and representation for eligible tenants facing eviction.",
        apply="https://lasoregon.org/locations/pendleton-regional-office/",
        phones=("541-276-6685",),
        hours="Phone intake weekdays 9 a.m. to noon and 1 p.m. to 5 p.m.",
        documents=(
            "Every notice from the landlord", "Court summons and complaint, with case number",
            _LEASE, "Rent receipts or payment records",
        ),
        cautions=(
            "Applying for rent help does not cancel a court date. Go to court as the summons says.",
        ),
        counties=SERVICE_COUNTIES,
        urgency=1,
    ),
    Program(
        id="eviction-defense-project",
        name="Eviction Defense Project (Oregon Law Center)",
        needs=("eviction", "legal"),
        run_by="Oregon Law Center",
        covers="Free lawyer help once an eviction court case has been filed.",
        apply="https://oregonlawcenter.org/eviction-defense-project/",
        phones=("888-585-9638",),
        hours="See website",
        documents=("Court case number", "Hearing date and time", "Summons and complaint"),
        urgency=1,
    ),
    Program(
        id="snap",
        name="SNAP food benefits (EBT card)",
        needs=("food",),
        run_by="Oregon Department of Human Services (ODHS), ONE system",
        covers="Monthly food money loaded to an Oregon Trail EBT card. Expedited "
               "benefits within 7 days are possible for very low income or cash.",
        apply="https://one.oregon.gov/",
        phones=("800-699-9075 (TTY 711)",),
        hours="Mon to Fri 7 a.m. to 6 p.m. Pacific",
        documents=(
            _ID_DOCS, _SSN, _INCOME_30, "Rent or mortgage amount (lease or receipt)",
            "Utility bills (heat, electric, phone)", "Bank balances",
        ),
        cautions=(
            "Submit the application even if documents are missing; the filing date sets "
            "the benefit start date. Ask for expedited SNAP if you have almost no money.",
            "An interview is required for every household (ODHS, from June 1, 2026).",
            "Adults without dependents may have work rules; exemptions: 833-947-1694.",
        ),
        urgency=2,
        sources=("https://www.oregon.gov/odhs/food/pages/snap-help.aspx",),
    ),
    Program(
        id="ohp",
        name="Oregon Health Plan (OHP / Medicaid)",
        needs=("health",),
        run_by="Oregon Health Authority through the ONE system",
        covers="Free health, dental, and mental health coverage. EOCCO is the local plan.",
        apply="https://one.oregon.gov/",
        phones=("800-699-9075 (TTY 711)",),
        hours="Mon to Fri 7 a.m. to 6 p.m. Pacific",
        documents=(_ID_DOCS, _SSN, _INCOME_30),
        cautions=(
            "One ONE application can cover SNAP, OHP, TANF, and child care together.",
            "Enrollment is open all year. Emergency care does not need to wait for approval.",
        ),
        urgency=2,
        sources=("https://www.oregon.gov/oha/hsd/ohp/pages/apply.aspx",),
    ),
    Program(
        id="eocco-hrsn",
        name="EOCCO Health-Related Social Needs housing benefit",
        needs=("housing", "eviction", "utilities"),
        run_by="Eastern Oregon Coordinated Care Organization",
        covers="For eligible OHP members: up to six months of past or future rent, "
               "plus some utility costs.",
        apply="https://www.eocco.com/web-forms/health-related-social-needs/",
        phones=("888-788-9821",),
        hours="Mon to Fri 7:30 a.m. to 5:30 p.m. Pacific",
        documents=(
            _LEASE, "Rent ledger or balance owed",
            "Two months of household income records (or the income attestation form)",
        ),
        cautions=(
            "Requires OHP with EOCCO. OHP Bridge members do not qualify.",
            "Decisions can take 30 to 60 days. Apply alongside CAPECO, not instead of it.",
            "Choose 'Connect with a service provider for help' if you want help applying.",
        ),
        urgency=2,
        sources=("https://www.eocco.com/members/Benefits-overview/Health-related-social-needs/Housing-benefits",),
    ),
    Program(
        id="section8",
        name="Section 8 Housing Choice Voucher and public housing",
        needs=("housing",),
        run_by="Umatilla County Housing Authority (UCHA)",
        covers="Long-term rent subsidy; you pay about 30 percent of income toward rent.",
        apply="https://www.umatillacountyhousing.org",
        phones=("541-567-3241",),
        hours="Weekdays about 9 a.m. to 4 p.m. (sources differ; call first)",
        documents=(
            "Completed pre-application (pick up at 155 SW Tenth St, Hermiston, or print one)",
            "No documents are needed at the pre-application stage",
            "Later: IDs, Social Security cards, birth certificates, income proof for all members",
        ),
        cautions=(
            "This is a waiting list, often about a year. It does not solve an urgent eviction.",
            "Keep the confirmation number and report any address or phone change, "
            "or you can be dropped from the list.",
            "Household income must be at or below 50 percent of area median income.",
            "Waiting-list status was last reported open in January 2026; confirm by phone.",
        ),
        counties=SERVICE_COUNTIES,
        urgency=3,
        sources=("https://affordablehousingonline.com/housing-authority/Oregon/Umatilla-County-Housing-Authority/OR007",),
    ),
    Program(
        id="liheap",
        name="Energy bill help (LIHEAP and shut-off assistance)",
        needs=("utilities",),
        run_by="CAPECO Energy Department",
        covers="One-time payment to your utility for heat or power; faster help with a shut-off notice.",
        apply="https://www.capeco-works.org/energy.html",
        phones=("Pendleton 541-276-1926", "Hermiston 541-289-7755"),
        hours="Mon to Thu 8 a.m. to 5 p.m., Fri 8 a.m. to noon; appointment required",
        documents=(
            _ID_DOCS, "Income proof for the previous month", "Current utility bill and account number",
            "Any shut-off or disconnect notice", "Social Security numbers for household members",
        ),
        cautions=("Say 'shut-off notice' on the phone if you have one; it is handled first.",),
        counties=SERVICE_COUNTIES,
        urgency=2,
        sources=("https://www.capeco-works.org/energy.html",),
    ),
    Program(
        id="tanf",
        name="TANF cash assistance (families with children)",
        needs=("income",),
        run_by="ODHS through the ONE system",
        covers="Monthly cash for low-income families with a child or a pregnancy.",
        apply="https://one.oregon.gov/",
        phones=("800-699-9075 (TTY 711)",),
        hours="Mon to Fri 7 a.m. to 6 p.m. Pacific",
        documents=(_ID_DOCS, _SSN, _INCOME_30, "Birth certificates or proof of children in the home"),
        urgency=3,
    ),
    Program(
        id="erdc",
        name="Employment Related Day Care (child care help)",
        needs=("childcare",),
        run_by="Oregon Department of Early Learning and Care",
        covers="Pays most child care costs while you work or look for work.",
        apply="https://one.oregon.gov/",
        phones=("800-699-9075 (TTY 711)",),
        hours="Mon to Fri 7 a.m. to 6 p.m. Pacific",
        documents=(_ID_DOCS, _INCOME_30, "Child care provider name"),
        urgency=3,
    ),
    Program(
        id="wic",
        name="WIC (pregnancy, infants, children under 5)",
        needs=("food", "health"),
        run_by="Umatilla County Public Health and Oregon WIC",
        covers="Healthy food, formula, and nutrition help.",
        apply="https://www.oregon.gov/oha/ph/healthypeoplefamilies/wic/pages/index.aspx",
        phones=("211",),
        hours="See local clinic",
        documents=(_ID_DOCS, "Proof of address", "Income proof (OHP or SNAP approval also counts)"),
        urgency=3,
    ),
    Program(
        id="unemployment",
        name="Unemployment Insurance (Frances Online)",
        needs=("income",),
        run_by="Oregon Employment Department",
        covers="Weekly payments after losing work through no fault of your own.",
        apply="https://frances.oregon.gov/",
        phones=("877-345-3484",),
        hours="See website",
        documents=("Employer names, addresses, and dates for the last 18 months", "Reason for separation", _SSN),
        cautions=("File weekly claims on time even while waiting for a decision.",),
        urgency=2,
    ),
    Program(
        id="lifeline",
        name="Lifeline and Oregon Telephone Assistance",
        needs=("phone",),
        run_by="FCC Lifeline and Oregon PUC",
        covers="Discounted or free phone or internet service. SNAP or OHP approval qualifies.",
        apply="https://apps.puc.state.or.us/otapapp/otapapp.aspx",
        phones=("800-848-4442 (TTY 800-648-3458)",),
        hours="Mon to Fri 9 a.m. to 4 p.m.",
        documents=("SNAP or OHP approval letter, or income proof", _ID_DOCS),
        cautions=("Send proof to the PUC within 30 days of applying online. Renew every year.",),
        urgency=3,
    ),
    Program(
        id="211info",
        name="211info (anything not listed here)",
        needs=("help", "housing", "food", "utilities", "eviction"),
        run_by="211info",
        covers="Live referrals to shelters, food boxes, rent funds, and local help.",
        apply="https://www.211info.org/",
        phones=("211", "Text your ZIP code to 898211"),
        hours="See website",
        documents=(),
        urgency=3,
    ),
)

_BY_ID = {program.id: program for program in PROGRAMS}
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def get_program(program_id: str) -> Program:
    """Return one program or raise ValueError listing valid identifiers."""
    try:
        return _BY_ID[program_id]
    except KeyError:
        raise ValueError(f"Unknown program {program_id!r}. Valid: {', '.join(_BY_ID)}") from None


def find_programs(needs: Iterable[str] = (), county: str = "") -> list[Program]:
    """Return programs matching any requested need, most urgent first."""
    wanted = {need.casefold() for need in needs}
    unknown = wanted - set(NEEDS)
    if unknown:
        raise ValueError(f"Unknown need(s): {', '.join(sorted(unknown))}. Valid: {', '.join(NEEDS)}")
    county = county.strip().casefold().removesuffix(" county")
    matches = []
    for program in PROGRAMS:
        if wanted and not wanted.intersection(program.needs):
            continue
        if county and program.counties and county not in program.counties:
            continue
        matches.append(program)
    return sorted(matches, key=lambda program: (program.urgency, program.name))


def build_packet(
    program_ids: Iterable[str],
    *,
    county: str = "",
    court_date: str = "",
    today: date | None = None,
) -> dict[str, Any]:
    """Build a local prep packet. Holds no personal identifiers and never submits."""
    programs = [get_program(program_id) for program_id in dict.fromkeys(program_ids)]
    if not programs:
        raise ValueError("Choose at least one program.")
    county_key = county.strip().casefold().removesuffix(" county")
    warnings = []
    for program in programs:
        if county_key and program.counties and county_key not in program.counties:
            warnings.append(f"{program.name} serves {', '.join(program.counties)} counties only.")
    days_to_court = None
    if court_date:
        if not _DATE.fullmatch(court_date):
            raise ValueError("Court date must be YYYY-MM-DD.")
        days_to_court = (date.fromisoformat(court_date) - (today or date.today())).days
        warnings.insert(0, f"Court date in {days_to_court} day(s). Attend it; rent help does not cancel it.")
        if not {"legal-aid-eviction", "eviction-defense-project"} & {p.id for p in programs}:
            warnings.append("A court case is pending. Add legal-aid-eviction and eviction-defense-project.")
    documents = list(dict.fromkeys(doc for program in programs for doc in program.documents))
    return {
        "schema_version": 1,
        "created_at": utc_now(),
        "status": "awaiting_review",
        "external_submission_performed": False,
        "county": county_key,
        "directory_region": DIRECTORY_REGION,
        "contact_checked_on": CONTACT_CHECKED_ON,
        "program_detail_checked_on": CHECKED_ON,
        "days_to_court": days_to_court,
        "warnings": warnings,
        "programs": [program.to_dict() for program in sorted(programs, key=lambda p: (p.urgency, p.name))],
        "combined_documents": documents,
        "note": "Agencies decide eligibility. Contacts were checked on "
                f"{CONTACT_CHECKED_ON}. Program details were last checked on {CHECKED_ON}; "
                "confirm hours and waiting list status by phone.",
    }


def render_markdown(packet: dict[str, Any]) -> str:
    """Render a packet as a printable checklist."""
    lines = ["# Benefits application checklist", "", "Oregon regional directory example. Confirm your location and agency eligibility.", ""]
    for warning in packet["warnings"]:
        lines.append(f"> **{warning}**")
    if packet["warnings"]:
        lines.append("")
    lines += ["## Documents to gather (all programs)", ""]
    lines += [f"- [ ] {doc}" for doc in packet["combined_documents"]] or ["- None needed to start"]
    for program in packet["programs"]:
        lines += [
            "", f"## {program['name']}", "",
            f"- What it covers: {program['covers']}",
            f"- Run by: {program['run_by']}",
            f"- Apply: {program['apply']}",
            f"- Phone: {'; '.join(program['phones'])}",
            f"- Hours: {program['hours']}",
        ]
        lines += [f"- Note: {caution}" for caution in program["cautions"]]
        lines.append("- [ ] Applied on: ________  Confirmation number: ________")
    lines += ["", f"_{packet['note']}_", ""]
    return "\n".join(lines)


def write_packet(packet: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    """Write the packet as JSON and Markdown under a private, gitignored directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = "benefits_packet_" + packet["created_at"].replace(":", "").replace("-", "")[:15]
    json_path = output_dir / f"{stem}.json"
    markdown_path = output_dir / f"{stem}.md"
    write_json(json_path, packet)
    markdown_path.write_text(render_markdown(packet), encoding="utf-8")
    return json_path, markdown_path


BENEFITS_MANUAL_ONLY_TOPICS = (
    "signature",
    "legal_attestation",
    "social_security_number",
    "bank_account",
    "login_credentials",
    "unrecognized_or_ambiguous_question",
)

REQUIRED_HOUSEHOLD_FIELDS = (
    "contact.first_name",
    "contact.last_name",
    "contact.date_of_birth",
    "contact.street",
    "contact.city",
    "contact.state",
    "contact.zip",
    "contact.phone",
    "contact.email",
    "household.size",
    "housing.rent_amount",
)


def load_benefits_profile(path: Path) -> dict[str, Any]:
    """Load a private household profile and require explicit form-fill consent."""
    profile = read_json(path)
    if not isinstance(profile.get("contact"), dict):
        raise ValueError("Benefits profile must contain a contact object.")
    if not profile.get("consents", {}).get("use_household_data_for_benefit_forms", False):
        raise ValueError(
            "Benefits profile consent is disabled. Set "
            "consents.use_household_data_for_benefit_forms to true after review."
        )
    return profile


def _missing_household_fields(profile: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    for dotted in REQUIRED_HOUSEHOLD_FIELDS:
        node: Any = profile
        for part in dotted.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        if node is None or (isinstance(node, str) and not node.strip()):
            missing.append(dotted)
    return missing


def build_benefit_answer_catalog(profile: dict[str, Any]) -> dict[str, Any]:
    """Map common benefit-form field families to truthful household profile values.

    Sensitive entries such as signatures, attestations, and Social Security
    numbers are always routed to a human. No answer is guessed from unrelated
    profile data.
    """
    contact = profile.get("contact", {})
    household = profile.get("household", {})
    housing = profile.get("housing", {})
    income = profile.get("income", {})
    first = str(contact.get("first_name") or "").strip()
    last = str(contact.get("last_name") or "").strip()
    fields = {
        "first_name": first,
        "last_name": last,
        "full_name": " ".join(part for part in (first, last) if part),
        "email": contact.get("email", ""),
        "phone": contact.get("phone", ""),
        "date_of_birth": contact.get("date_of_birth", ""),
        "street_address": contact.get("street", ""),
        "city": contact.get("city", ""),
        "state": contact.get("state", ""),
        "zip": contact.get("zip", ""),
        "household_size": household.get("size"),
        "monthly_income": income.get("monthly_amount"),
        "rent_amount": housing.get("rent_amount"),
        "landlord_name": housing.get("landlord_name", ""),
        "landlord_phone": housing.get("landlord_phone", ""),
    }
    return {
        "known_fields": fields,
        "supported_controls": ["text", "textarea", "select", "radio", "checkbox", "file_upload"],
        "manual_only_topics": list(BENEFITS_MANUAL_ONLY_TOPICS),
        "unknown_field_policy": "pause_and_request_human_answer",
    }


def build_form_packet(program_id: str, profile: dict[str, Any], packet_dir: Path) -> Path:
    """Write one approval-gated browser-fill packet for a program's official form.

    The packet reuses the BrowserUseRunner contract: the runner scopes the
    allowed domain and binds approval receipts to packet["job"]["id"] and
    packet["job"]["url"], so benefit packets carry that same shape. The default
    action stays fill_only, which fills known fields and reports every remaining
    control for a human. Nothing is submitted by this module.
    """
    program = get_program(program_id)
    upload_paths = [str(raw) for raw in profile.get("upload_paths", []) if str(raw).strip()]
    packet = {
        "schema_version": 2,
        "form_kind": "benefit_application",
        "job": {
            "id": program.id,
            "title": f"{program.name} application",
            "url": program.apply,
            "location": "",
        },
        "candidate": {
            "contact": dict(profile.get("contact", {})),
            "household": dict(profile.get("household", {})),
            "housing": dict(profile.get("housing", {})),
            "income": dict(profile.get("income", {})),
            "upload_paths": upload_paths,
            "resume_path": "",
            "resume_required": False,
        },
        "form_answer_catalog": build_benefit_answer_catalog(profile),
        "benefit_program": program.to_dict(),
        "unresolved_questions": _missing_household_fields(profile),
        "review_required": True,
        "approval": "pending",
        "external_submission_performed": False,
        "prepared_at": utc_now(),
    }
    packet_dir.mkdir(parents=True, exist_ok=True)
    packet_path = packet_dir / f"{program.id}.json"
    write_json(packet_path, packet)
    return packet_path
