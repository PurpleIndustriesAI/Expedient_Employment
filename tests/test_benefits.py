"""Tests for the public-benefit catalog, checklist packets, and brokered tools."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from job_pipeline.app_tools import JobPipelineToolAdapter
from job_pipeline.benefits import PROGRAMS, build_packet, find_programs, write_packet
from job_pipeline.cli import main
from job_pipeline.tool_broker import ToolBroker, ToolContext


class BenefitsTests(unittest.TestCase):
    def test_catalog_covers_requested_programs_with_official_routes(self) -> None:
        ids = {program.id for program in PROGRAMS}
        self.assertTrue({"snap", "section8", "ohp", "capeco-eviction", "eocco-hrsn", "liheap"} <= ids)
        for program in PROGRAMS:
            self.assertTrue(program.apply.startswith("https://"), program.id)
            self.assertTrue(program.phones, program.id)

    def test_eviction_need_puts_urgent_help_first_and_filters_county(self) -> None:
        programs = find_programs(["eviction"], county="Umatilla County")
        self.assertEqual(programs[0].urgency, 1)
        self.assertIn("capeco-eviction", [p.id for p in programs])
        self.assertNotIn("capeco-eviction", [p.id for p in find_programs(["eviction"], county="Multnomah")])
        with self.assertRaises(ValueError):
            find_programs(["crypto"])

    def test_packet_flags_court_date_and_never_submits(self) -> None:
        packet = build_packet(["capeco-eviction", "snap"], court_date="2026-10-24", today=date(2026, 10, 19))
        self.assertEqual(packet["status"], "awaiting_review")
        self.assertFalse(packet["external_submission_performed"])
        self.assertEqual(packet["days_to_court"], 5)
        self.assertIn("Attend it", packet["warnings"][0])
        self.assertTrue(any("legal-aid-eviction" in w for w in packet["warnings"]))
        with self.assertRaises(ValueError):
            build_packet(["snap"], court_date="10/24/2026")
        with self.assertRaises(ValueError):
            build_packet(["unknown"])

    def test_packet_files_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            json_path, markdown_path = write_packet(build_packet(["section8"]), Path(temp))
            self.assertEqual(json.loads(json_path.read_text(encoding="utf-8"))["programs"][0]["id"], "section8")
            self.assertIn("- [ ]", markdown_path.read_text(encoding="utf-8"))
            self.assertEqual(main(["benefits", "packet", "snap", "ohp", "--output-dir", temp]), 0)
            self.assertEqual(main(["benefits", "list", "--need", "food"]), 0)

    def test_brokered_benefit_tools(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            broker = ToolBroker(list(JobPipelineToolAdapter(Path(temp)).tool_specs()))
            context = ToolContext(actor="assistant", request_id="benefits-test")
            found = broker.invoke("benefits.programs.find", {"needs": ["housing"]}, context)
            self.assertIn("section8", [p["id"] for p in found.data])
            prepared = broker.invoke("benefits.checklist.prepare", {"program_ids": ["liheap"]}, context)
            self.assertTrue(Path(prepared.data["files"]["markdown"]).is_file())


if __name__ == "__main__":
    unittest.main()
