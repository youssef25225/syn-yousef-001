import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BRIEF = ROOT / "brief" / "sample_brief.json"
EXPECTED = ROOT / "validation" / "expected_result.json"
ACTUAL = ROOT / "validation" / "actual_result.json"
CHECK_NAMES = [
    "required_fields_presence",
    "objectives_not_empty",
    "requirements_not_empty",
    "deliverables_not_empty",
    "requirements_coverage",
    "deliverables_coverage",
    "project_details_consistency",
    "no_information_loss",
]

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def emulator():
    spec = importlib.util.spec_from_file_location("emulator", ROOT / "validation" / "emulate_validator_offline.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def test_local_brief_checks_pass():
    r = subprocess.run([sys.executable, str(ROOT / "validation" / "check_brief_local.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr

def test_brief_has_no_surrounding_whitespace_or_duplicates():
    b = load(BRIEF)
    for k in ("objectives", "requirements", "constraints", "deliverables"):
        assert all(x == x.strip() for x in b[k]), k
        assert len(b[k]) == len(set(b[k])), k

def test_requirement_ids_unique_and_ordered():
    ids = [r.split(":", 1)[0] for r in load(BRIEF)["requirements"]]
    assert len(ids) == len(set(ids))
    assert [i for i in ids if i.startswith("FR-")] == [f"FR-{n:02d}" for n in range(1, 11)]
    assert [i for i in ids if i.startswith("NFR-")] == [f"NFR-{n:02d}" for n in range(1, 6)]

def test_emulator_matches_expected_result():
    status, score, checks, errors, warnings = emulator().run(load(BRIEF))
    exp = load(EXPECTED)
    assert [n for n, _ in checks] == CHECK_NAMES == [c["name"] for c in exp["checks"]]
    assert status == exp["validation_status"]
    assert score == exp["score"]
    assert len(checks) == exp["total_checks"]
    assert sum(p for _, p in checks) == exp["passed_checks"]
    assert len(errors) == exp["errors"]
    assert len(warnings) == exp["warnings"]

@pytest.mark.parametrize(
    "field,value,failed",
    [
        ("objectives", ["  "], "objectives_not_empty"),
        ("requirements", [], "requirements_not_empty"),
        ("deliverables", [""], "deliverables_not_empty"),
        ("timeline", "   ", "required_fields_presence"),
    ],
)
def test_emulator_fails_on_broken_brief(field, value, failed):
    b = load(BRIEF)
    b[field] = value
    status, score, _, errors, _ = emulator().run(b)
    assert status == "FAIL"
    assert score < 100
    assert failed in errors

def test_emulator_warns_on_empty_budget_and_constraints():
    b = load(BRIEF)
    b["budget"] = ""
    b["constraints"] = []
    _, _, _, _, warnings = emulator().run(b)
    assert len(warnings) == 2

def test_expected_and_actual_records_are_separate():
    exp, act = load(EXPECTED), load(ACTUAL)
    assert exp["record_type"] == "EXPECTED_RESULT"
    assert act["record_type"] == "ACTUAL_RESULT"
    assert exp["case_id"] == act["case_id"] == load(BRIEF)["case_id"]

def test_actual_result_not_recorded_before_api_run():
    act = load(ACTUAL)
    if act["execution_status"] == "PENDING_APPROVAL":
        assert act["validation_status"] == "NOT_RUN"
        assert act["score"] is None
        assert act["errors"] == [] and act["warnings"] == []

@pytest.mark.skip(reason="Actual API validation has not been run (pending approval of the test environment).")
def test_actual_matches_expected():
    ...

