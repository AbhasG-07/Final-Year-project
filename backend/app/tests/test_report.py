from __future__ import annotations

import asyncio

from app.config import Settings
from app.rules import rule_registry
from app.services.report_service import export_json, generate_report, render_html, render_pdf
from app.tests.conftest import analysis_record

SETTINGS = Settings(provider="fixture", allow_fixture_mode=True, report_llm_enabled=False)


def build():
    record = analysis_record()
    rules = rule_registry.evaluate(record)
    report = asyncio.run(generate_report(record=record, rules=rules, settings=SETTINGS))
    return record, rules, report


def test_report_has_all_sections_and_traceable_rules():
    record, rules, report = build()

    assert len(report.sections) == 15
    assert report.sections[0].id == "executive_summary"
    assert report.sections[-1].id == "final_specification"
    assert report.status == "draft_for_expert_review"
    assert report.rule_ids
    assert set(report.rule_ids).issubset(set(rule_registry.all_rule_ids()) | {"CON-ASM-01", "CON-ASM-02"})
    assert "not identify fibre composition" in report.disclaimer.lower()
    assert "decision support" in report.executive_summary.lower()


def test_report_uses_rules_not_llm_invention():
    record, rules, report = build()

    final = next(s for s in report.sections if s.id == "final_specification")
    row = {r[0]: r[1] for r in final.tables[0].rows}
    assert row["Primary machine family"] == rules.primary_machine["machine_class"]
    assert row["Measured GSM"] == "210 g/m2"
    assert "DRAFT" in row["Production release"]


def test_html_and_pdf_render():
    record, rules, report = build()
    html = render_html(report, record, rules, SETTINGS)
    assert "FABRICSPEC" in html
    assert "15. Final consolidated manufacturing specification" in html
    assert "<script" not in html.lower()

    pdf = render_pdf(report, record, rules, SETTINGS)
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 10_000


def test_json_export_matches_intermediate_data():
    record, rules, report = build()
    payload = export_json(report, record, rules)
    assert payload["analysis"]["id"] == record.id
    assert payload["classification"]["structure"]["value"] == "woven"
    assert payload["rule_engine"]["engine_version"] == "1.0.0"
    assert payload["report"]["executive_summary"] == report.executive_summary
