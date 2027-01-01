"""Astra 6.2. Offline evaluation of the official employer directory."""
import copy
import csv
from datetime import date
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import unittest
from urllib.parse import urlsplit
from unittest.mock import patch

import sys

ROOT = Path(__file__).resolve().parents[1] / "docs" / "Career_Directory"
sys.path.insert(0, str(ROOT))
import Career_Directory_Check as check

TODAY = date(2026, 12, 22)


class Links(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.tags = []
        self.feed(page.decode("utf-8"))

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class CareerDirectory(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / "Employer_Routes.json").read_bytes()
        self.data = check.load_snapshot(self.raw)

    def test_official_employer_routes_with_one_company_info_page(self):
        rows = check.validate(self.data, TODAY)
        self.assertEqual(len(rows), 28)
        self.assertEqual(sum(r["source_kind"] == "employer_careers" for r in rows), 27)
        company = [r for r in rows if r["source_kind"] == "company_information"]
        self.assertEqual([(r["id"], r["url"]) for r in company], [("qdrant", "https://qdrant.tech/about-us/")])
        self.assertTrue(all(r["kind"] == "company_lead" for r in rows))
        self.assertTrue(all(r["eligibility"] == r["vacancy_status"] == r["application_status"] == "unknown" for r in rows))

    def test_need_literal_url_pin_not_just_mapped_domain(self):
        for url in (
                "http://www.adobe.com/careers.html",
                "https://www.adobe.com/careers.html?example=1",
                "https://www.adobe.com/careers.html#filter",
                "https://www.adobe.com:443/careers.html",
                "https://www.adobe.com/alternate",
                "https://www.adobe.com.invalid/careers.html"):
            with self.subTest(url=url):
                d = copy.deepcopy(self.data)
                d["records"][0]["url"] = url
                with self.assertRaisesRegex(ValueError, "^route_pin_mismatch$"):
                    check.validate(d, TODAY)

    def test_private_fields_and_source_records_never_fit_the_public_shape(self):
        for field in ("creator", "source_excerpt", "employer_message", "application", "requisition", "pay"):
            with self.subTest(field=field):
                d = copy.deepcopy(self.data)
                d["records"][0][field] = "synthetic"
                with self.assertRaisesRegex(ValueError, "^invalid_route_fields$"):
                    check.validate(d, TODAY)

    def test_false_status_and_salary_held(self):
        for key, value in (("kind", "listing"), ("eligibility", "verified"), ("application_status", "submitted"),
                           ("vacancy_status", "open")):
            with self.subTest(key=key):
                d = copy.deepcopy(self.data)
                d["records"][0][key] = value
                with self.assertRaisesRegex(ValueError, "^company_lead_only$"):
                    check.build_exports(d, TODAY)

    def test_wrong_data_size_dates_and_duplicate_keys(self):
        for b in (b"", b"{" * (check.LIMIT + 1)):
            with self.assertRaisesRegex(ValueError, "^invalid_snapshot_size$"):
                check.load_snapshot(b)
        for value in ("2026-99-12", "20261221", 123):
            d = copy.deepcopy(self.data)
            d["snapshot_date"] = value
            with self.assertRaisesRegex(ValueError, "^invalid_snapshot_date$"):
                check.validate(d, TODAY)
        with self.assertRaisesRegex(ValueError, "^future_snapshot$"):
            check.validate(self.data, date(2026, 12, 21))
        with self.assertRaisesRegex(ValueError, "^duplicate_json_key$"):
            check.load_snapshot(b'{"id":0,"id":1}')

    def test_one_id_one_route_in_pinned_order(self):
        d = copy.deepcopy(self.data)
        d["records"][0], d["records"][1] = d["records"][1], d["records"][0]
        with self.assertRaisesRegex(ValueError, "^route_order$"):
            check.validate(d, TODAY)
        d["records"][0] = d["records"][1]
        with self.assertRaisesRegex(ValueError, "^unapproved_or_duplicate_route$"):
            check.validate(d, TODAY)

    def test_pins_include_name_category_type(self):
        for key, value in (("company", "Place"), ("category", "unknown"), ("source_kind", "discovered")):
            d = copy.deepcopy(self.data)
            d["records"][0][key] = value
            with self.assertRaisesRegex(ValueError, "^route_pin_mismatch$"):
                check.validate(d, TODAY)

    def test_untrusted_tag_forms_rejected(self):
        for t in ("=", "x y", "<script>", "a" * 40, "général", "abc\n", None):
            d = copy.deepcopy(self.data)
            d["records"][0]["tags"] = [t]
            with self.assertRaisesRegex(ValueError, "^invalid_tags$"):
                check.validate(d, TODAY)

    def test_reused_csv_formula_guard_handles_padding_and_fullwidth(self):
        for cell in (" =SUM(1,2)", "　＋1", "＠SUM", "-3", "=cmd"):
            with self.assertRaisesRegex(ValueError, "^unsafe_csv_formula_prefix$"):
                check.csv_display_value(cell)
        for cell in ("\tdata", "line\nbreak", "name\u200b", "a\u2028b", "a\x00b"):
            with self.assertRaisesRegex(ValueError, "^unsafe_csv_control$"):
                check.csv_display_value(cell)
        for cell in ("Research, Design", "  literal", "Employer page"):
            self.assertEqual(check.csv_display_value(cell), cell)

    def test_exact_generated_export_bytes_and_only_expected_external_links(self):
        first = check.build_exports(self.data, TODAY)
        self.assertEqual(first, check.build_exports(self.data, date(2026, 12, 23)))
        for name, b in first.items():
            self.assertEqual(b, (ROOT / name).read_bytes())
        parsed = Links(first["Index.html"])
        hrefs = [a["href"] for tag, a in parsed.tags if tag == "a"]
        links = [h for h in hrefs if urlsplit(h).scheme]
        self.assertEqual(sorted(links), sorted(r["url"] for r in self.data["records"]))
        for bad in ("script", "iframe", "form", "img", "embed", "object"):
            self.assertFalse(any(tag == bad for tag, _ in parsed.tags))
        self.assertFalse(any(any(key.startswith("on") for key in a) for _, a in parsed.tags))
        ids = {a["id"] for _, a in parsed.tags if "id" in a}
        self.assertEqual({h[1:] for h in hrefs if h.startswith("#")}, ids)

    def test_csv_rows_hold_only_known_columns_and_exact_routes(self):
        generated = check.build_exports(self.data, TODAY)
        r = csv.DictReader(io.StringIO(generated["Companies.csv"].decode(), newline=""))
        self.assertEqual(r.fieldnames, ["id", "company", "kind", "category", "tags", "url", "source_kind",
                                         "vacancy_status", "eligibility", "application_status"])
        rows = list(r)
        self.assertEqual([(x["id"], x["url"]) for x in rows], [(x["id"], x["url"]) for x in self.data["records"]])

    def test_read_only_entrypoint_verifies_exact_exports(self):
        class FixedDate:
            @staticmethod
            def today():
                return TODAY
        with patch.object(check, "date", FixedDate):
            # Keep the real calendar's fromisoformat inside validate.
            def parse(iso):
                return date.fromisoformat(iso)
            FixedDate.fromisoformat = staticmethod(parse)
            self.assertEqual(check.check(), (28, 2))
