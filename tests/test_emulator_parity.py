import json
import os

import pytest

from tests.helpers import ROOT, load_module

parity = load_module("check_emulator_parity", "validation/check_emulator_parity.py")
RECORD = json.loads((ROOT / "validation" / "emulator_parity.json").read_text(encoding="utf-8"))

def test_recorded_run_compared_both_loss_modes_and_all_matched():
    assert RECORD["compared"] == RECORD["matched"] == 28
    assert {c["simulate_loss"] for c in RECORD["comparisons"]} == {True, False}
    assert len({c["case"] for c in RECORD["comparisons"]}) == 14

def test_recorded_run_covers_pass_fail_and_warning_outcomes():
    original = [c["original"] for c in RECORD["comparisons"]]
    assert {o["status"] for o in original} == {"PASS", "FAIL"}
    assert {o["score"] for o in original} == {100, 88, 75}
    assert any(o["warnings"] for o in original)

def test_schema_rejection_is_recorded_as_a_difference():
    assert all(c["original"] == "rejected" for c in RECORD["schema_rejection_cases"])
    assert "422" in RECORD["documented_difference"]

def test_mutation_set_is_valid_for_the_local_schema_checks():
    base = json.loads((ROOT / "brief" / "sample_brief.json").read_text(encoding="utf-8"))
    for name, brief in parity.mutations(base).items():
        assert isinstance(brief, dict), name

@pytest.mark.skipif("SYN_ORIGINAL_APP" not in os.environ, reason="set SYN_ORIGINAL_APP to a directory containing the original app/ package")
def test_emulator_matches_original_source(tmp_path, monkeypatch):
    monkeypatch.setattr(parity, "OUT", tmp_path / "parity.json")
    record = parity.main(os.environ["SYN_ORIGINAL_APP"])
    assert record["matched"] == record["compared"]



def test_compare_detects_generated_package_differences():
    original = {
        "status": "PASS", "score": 100, "checks": [("check_a", True)],
        "failed_checks": [], "error_count": 0, "warnings": [],
        "package": {"objectives": ["A"], "assumptions": []},
    }
    emulated = {**original, "package": {"objectives": ["B"], "assumptions": []}}
    assert not parity.compare(original, emulated)


def test_compare_requires_package_on_both_sides():
    original = {
        "status": "PASS", "score": 100, "checks": [("check_a", True)],
        "failed_checks": [], "error_count": 0, "warnings": [],
        "package": {"objectives": ["A"]},
    }
    emulated = {key: value for key, value in original.items() if key != "package"}
    assert not parity.compare(original, emulated)


def test_compare_accepts_identical_validation_and_package_outputs():
    result = {
        "status": "PASS", "score": 100, "checks": [("check_a", True)],
        "failed_checks": [], "error_count": 0, "warnings": [],
        "package": {"objectives": ["A"], "assumptions": []},
    }
    assert parity.compare(result, dict(result))


def test_historical_record_explicitly_excludes_package_parity():
    scope = RECORD["historical_scope"]
    assert scope["validation_outcomes_only"] is True
    assert scope["package_parity_recorded"] is False
    assert "did NOT" in scope["clarification"]
