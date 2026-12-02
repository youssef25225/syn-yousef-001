import pytest

from tests.helpers import load_brief, load_module

emu = load_module("emulator", "validation/emulate_validator_offline.py")

CHECKS = [
    "required_fields_presence", "objectives_not_empty", "requirements_not_empty", "deliverables_not_empty",
    "requirements_coverage", "deliverables_coverage", "project_details_consistency", "no_information_loss",
]

def test_sample_brief_passes_all_eight_checks_in_order():
    status, score, checks, errors, warnings = emu.run(load_brief())
    assert (status, score, errors, warnings) == ("PASS", 100, [], [])
    assert [n for n, _ in checks] == CHECKS
    assert all(p for _, p in checks)

def test_simulated_loss_fails_requirements_coverage_with_score_88():
    status, score, _, errors, _ = emu.run(load_brief(), simulate_loss=True)
    assert (status, score, errors) == ("FAIL", 88, ["requirements_coverage"])

def test_simulated_loss_on_single_requirement_fails_two_checks():
    b = load_brief()
    b["requirements"] = b["requirements"][:1]
    status, score, _, errors, _ = emu.run(b, simulate_loss=True)
    assert (status, score) == ("FAIL", 75)
    assert errors == ["requirements_not_empty", "requirements_coverage"]

def test_missing_budget_warns_but_passes():
    b = load_brief()
    del b["budget"]
    status, score, _, _, warnings = emu.run(b)
    assert (status, score) == ("PASS", 100)
    assert warnings == ["Budget is unspecified in the project brief."]

def test_empty_budget_string_warns_but_passes():
    b = load_brief()
    b["budget"] = ""
    assert emu.run(b)[4] == ["Budget is unspecified in the project brief."]

def test_missing_constraints_warns_but_passes():
    b = load_brief()
    del b["constraints"]
    status, score, _, _, warnings = emu.run(b)
    assert (status, score) == ("PASS", 100)
    assert warnings == ["No explicit constraints were defined in the project brief."]

def test_missing_budget_and_constraints_give_two_warnings():
    b = load_brief()
    del b["budget"]
    del b["constraints"]
    assert len(emu.run(b)[4]) == 2

def test_whitespace_is_stripped_before_checks():
    b = load_brief()
    b["client_name"] = "  " + b["client_name"] + "  "
    b["objectives"] = b["objectives"] + ["", "   "]
    assert emu.run(b)[:2] == ("PASS", 100)

def test_duplicate_requirements_do_not_fail_any_check():
    b = load_brief()
    b["requirements"] = b["requirements"] + [b["requirements"][0]]
    assert emu.run(b)[:2] == ("PASS", 100)

@pytest.mark.parametrize("field,value,failed", [
    ("objectives", ["  "], "objectives_not_empty"),
    ("requirements", [], "requirements_not_empty"),
    ("deliverables", [""], "deliverables_not_empty"),
    ("timeline", "   ", "required_fields_presence"),
])
def test_emptied_field_fails_the_matching_check(field, value, failed):
    b = load_brief()
    b[field] = value
    status, score, _, errors, _ = emu.run(b)
    assert status == "FAIL" and score < 100 and failed in errors

def test_score_is_rounded_percentage_of_passed_checks():
    b = load_brief()
    b["objectives"] = []
    b["deliverables"] = []
    _, score, checks, _, _ = emu.run(b)
    assert score == round(sum(p for _, p in checks) / 8 * 100)

