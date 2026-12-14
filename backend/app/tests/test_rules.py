from __future__ import annotations

from app.rules import finishing, garment_construction, loom_selection, rule_registry, yarn_preparation
from app.tests.conftest import rule_inputs


def test_jacquard_selects_jacquard_primary():
    result = loom_selection.evaluate(rule_inputs(weave="jacquard"))
    assert result.primary_machine is not None
    assert "jacquard" in result.primary_machine["machine_class"].lower()
    assert any(r.rule_id == "LOOM-020" for r in result.recommendations)
    assert result.human_review_required


def test_plain_high_volume_mentions_air_jet():
    result = loom_selection.evaluate(rule_inputs(weave="plain", production_volume_m=50_000))
    ids = {r.rule_id for r in result.recommendations}
    assert {"LOOM-040", "LOOM-V03"} <= ids
    text = " ".join(r.recommendation for r in result.recommendations).lower()
    assert "air-jet" in text


def test_knitted_jersey_selects_circular_knitting():
    result = loom_selection.evaluate(
        rule_inputs(structure="knitted", weave="not_applicable", knit="jersey", stitches=["overlock"])
    )
    assert result.primary_machine is not None
    assert "circular" in result.primary_machine["machine_class"].lower()
    assert any("flat v-bed" in a["machine_class"].lower() for a in result.machine_alternatives)


def test_unknown_structure_returns_no_machine():
    result = loom_selection.evaluate(
        rule_inputs(structure="unknown", weave="unknown", knit="unknown", has_macro=False)
    )
    assert result.status == "insufficient_input"
    assert result.primary_machine is None
    assert any(r.rule_id == "LOOM-000" for r in result.recommendations)


def test_loom_never_returns_exact_model():
    result = loom_selection.evaluate(rule_inputs())
    text = " ".join(r.recommendation for r in result.recommendations)
    assert "machine class" in result.notes[0].lower()
    # No vendor model numbers or brand names.
    for vendor in ("Toyota", "Picanol", "Sulzer", "Dornier", "Vamatex"):
        assert vendor.lower() not in text.lower()


def test_yarn_chain_preserves_paper_sequence():
    result = yarn_preparation.evaluate(rule_inputs())
    keys = [step.key for step in result.process_chain]
    assert keys[:4] == ["opening", "carding", "combing", "drawing"]
    assert keys[-1] == "winding"
    combing = result.process_chain[2]
    assert combing.applicability == "conditional"


def test_yarn_withholds_parameters_for_unknown_fibre():
    result = yarn_preparation.evaluate(
        rule_inputs(declared_material=None, declared_fibers=[], cellulosic_declared=False)
    )
    assert any(r.rule_id == "YRN-040" for r in result.recommendations)
    assert result.human_review_required
    text = " ".join(r.recommendation for r in result.recommendations)
    assert "temperature" not in text.lower()


def test_mercerisation_withheld_without_composition():
    result = finishing.evaluate(
        rule_inputs(declared_material=None, declared_fibers=[], cellulosic_declared=False,
                    thermoplastic_declared=False, protein_declared=False)
    )
    step = next(s for s in result.process_chain if s.key == "mercerisation")
    assert step.applicability == "withheld"
    trace = next(r for r in result.recommendations if r.rule_id == "FIN-004")
    assert trace.human_confirmation_required


def test_mercerisation_rejected_for_protein():
    result = finishing.evaluate(
        rule_inputs(declared_material="100% wool", declared_fibers=["wool"],
                    cellulosic_declared=False, protein_declared=True)
    )
    step = next(s for s in result.process_chain if s.key == "mercerisation")
    assert step.applicability == "not_applicable"


def test_heat_setting_requires_thermoplastic():
    result = finishing.evaluate(
        rule_inputs(declared_material="100% cotton", declared_fibers=["cotton"],
                    cellulosic_declared=True, thermoplastic_declared=False)
    )
    step = next(s for s in result.process_chain if s.key == "heat_setting")
    assert step.applicability == "not_applicable"
    assert any(r.rule_id == "FIN-005" for r in result.recommendations)


def test_desizing_not_applied_to_knits():
    result = finishing.evaluate(
        rule_inputs(structure="knitted", weave="not_applicable", knit="jersey")
    )
    assert all(step.key != "desizing" for step in result.process_chain)
    assert any(r.rule_id == "FIN-000" for r in result.recommendations)


def test_finishing_never_emits_recipe_numbers():
    result = finishing.evaluate(rule_inputs())
    text = " ".join(
        [s.rationale for s in result.process_chain]
        + [r.recommendation for r in result.recommendations]
    ).lower()
    for forbidden in ("°c", " g/l", "ph ", "minutes at", "concentration of"):
        assert forbidden not in text


def test_lockstitch_maps_to_iso_301():
    result = garment_construction.evaluate(rule_inputs(stitches=["lockstitch"]))
    trace = next(r for r in result.recommendations if r.rule_id == "CON-301")
    assert "ISO 4915:301" in trace.recommendation
    assert "Class 1" in trace.recommendation


def test_missing_stitch_is_flagged_not_invented():
    result = garment_construction.evaluate(rule_inputs(stitches=[]))
    assert any(r.rule_id == "CON-000" for r in result.recommendations)
    assert any("provisional" in r.title.lower() for r in result.recommendations)


def test_knit_construction_uses_ballpoint_and_coverstitch_rule():
    result = garment_construction.evaluate(
        rule_inputs(structure="knitted", weave="not_applicable", knit="jersey", stitches=["coverstitch"])
    )
    needle = next(r for r in result.recommendations if r.rule_id == "CON-NEEDLE")
    assert "ballpoint" in needle.recommendation.lower()
    assert any(r.rule_id == "CON-602" for r in result.recommendations)


def test_fibre_detection_handles_blend_and_case():
    fibre = rule_registry.detect_fibres("60% Cotton / 40% Recycled Polyester")
    assert fibre["cellulosic"] is True
    assert fibre["thermoplastic"] is True
    assert fibre["blend"] is True
    assert "cotton" in fibre["declared_fibers"]
    assert "polyester" in fibre["declared_fibers"]


def test_rule_engine_is_reproducible():
    from app.rules.rule_registry import evaluate
    from app.tests.conftest import analysis_record

    record = analysis_record()
    first = evaluate(record)
    second = evaluate(record)
    assert [r.rule_id for r in first.flattened_rules()] == [r.rule_id for r in second.flattened_rules()]
    assert first.primary_machine == second.primary_machine
    assert first.overall_missing_information == second.overall_missing_information


def test_rule_engine_never_fabricates_machine_model():
    from app.rules.rule_registry import evaluate
    from app.tests.conftest import analysis_record

    rules = evaluate(analysis_record())
    dump = " ".join(str(r.recommendation) for r in rules.flattened_rules())
    assert "exact model" not in dump.lower()
    assert "supplier" in dump.lower() or "confirm" in dump.lower()


def test_knitted_width_does_not_recommend_weaving_machines():
    result = loom_selection.evaluate(
        rule_inputs(
            structure="knitted",
            weave="not_applicable",
            knit="jersey",
            fabric_width_cm=420,
            production_volume_m=50_000,
        )
    )
    text = " ".join(r.recommendation for r in result.recommendations).lower()
    assert "projectile" not in text
    assert "air-jet" not in text
    assert any(r.rule_id == "LOOM-KW01" for r in result.recommendations)
    assert any(r.rule_id in ("LOOM-KV02", "LOOM-KV03") for r in result.recommendations)


def test_modern_air_jet_width_is_not_flagged_as_wide():
    result = loom_selection.evaluate(rule_inputs(fabric_width_cm=300))
    ids = {r.rule_id for r in result.recommendations}
    assert "LOOM-W01" not in ids
    wide = loom_selection.evaluate(rule_inputs(fabric_width_cm=420))
    assert any(r.rule_id == "LOOM-W01" for r in wide.recommendations)


def test_satin_rule_acknowledges_four_harness_satin():
    result = loom_selection.evaluate(rule_inputs(weave="satin"))
    trace = next(r for r in result.recommendations if r.rule_id == "LOOM-060")
    assert "Four-harness satin exists" in trace.recommendation
    assert "at least five harnesses" not in trace.recommendation
    assert "4-, 5-, and 8-harness" in result.primary_machine["reason"]


def test_water_jet_only_raised_for_hydrophobic_thermoplastic():
    result = loom_selection.evaluate(
        rule_inputs(declared_material="100% polyester", declared_fibers=["polyester"],
                    cellulosic_declared=False, protein_declared=False, thermoplastic_declared=True)
    )
    assert any(r.rule_id == "LOOM-WJ" for r in result.recommendations)
    cotton = loom_selection.evaluate(rule_inputs())
    assert all(r.rule_id != "LOOM-WJ" for r in cotton.recommendations)


def test_embossing_withheld_without_thermoplastic_or_resin():
    result = finishing.evaluate(
        rule_inputs(surface_finishes=["embossed"], declared_material="100% cotton",
                    declared_fibers=["cotton"], cellulosic_declared=True, thermoplastic_declared=False)
    )
    step = next(s for s in result.process_chain if s.key == "embossing")
    assert step.applicability == "withheld"
    trace = next(r for r in result.recommendations if r.rule_id == "FIN-010")
    assert "withheld" in trace.recommendation.lower()


def test_unresolved_weave_does_not_imply_a_machine_from_volume():
    result = loom_selection.evaluate(rule_inputs(weave="unknown", production_volume_m=50_000))
    ids = {r.rule_id for r in result.recommendations}
    assert result.primary_machine is None
    assert "LOOM-V03" not in ids
    assert "LOOM-V02" not in ids
    assert "LOOM-W01" not in ids
    assert any("not used to select a machine" in note for note in result.notes)
