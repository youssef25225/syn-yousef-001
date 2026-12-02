import pytest

from tests.helpers import ROOT, load_brief as sample, load_module

local = load_module("check_brief_local", "validation/check_brief_local.py")

MINIMAL = {
    "case_id": "SYN-YOUSEF-001",
    "client_name": "c",
    "project_title": "AI Arabic Document Summarization Assistant",
    "project_description": "d",
    "objectives": ["o"],
    "requirements": ["r"],
    "deliverables": ["x"],
    "timeline": "t",
}

def test_sample_brief_has_no_structural_problems():
    assert local.structural_problems(sample()) == []

def test_minimal_brief_without_optional_fields_is_structurally_valid():
    assert local.structural_problems(MINIMAL) == []

def test_budget_and_constraints_are_not_required():
    problems = local.structural_problems(MINIMAL)
    assert not any("budget" in p or "constraints" in p for p in problems)

def test_budget_null_is_accepted():
    assert local.structural_problems({**MINIMAL, "budget": None}) == []

@pytest.mark.parametrize("field", ["case_id", "client_name", "project_title", "project_description",
                                   "objectives", "requirements", "deliverables", "timeline"])
def test_missing_required_field_is_reported(field):
    b = sample()
    del b[field]
    assert any(f"missing required field: {field}" in p for p in local.structural_problems(b))

@pytest.mark.parametrize("field", ["case_id", "client_name", "project_title", "project_description", "timeline"])
def test_blank_string_field_is_reported(field):
    b = sample()
    b[field] = "   "
    assert any(f"{field} is blank" in p for p in local.structural_problems(b))

def test_string_instead_of_list_is_rejected():
    b = sample()
    b["requirements"] = "FR-01: something"
    assert any("requirements must be a list" in p for p in local.structural_problems(b))

def test_integer_inside_list_is_rejected():
    b = sample()
    b["objectives"] = ["ok", 42]
    assert any("objectives[1] must be a string" in p for p in local.structural_problems(b))

def test_object_inside_list_is_rejected():
    b = sample()
    b["deliverables"] = [{"name": "x"}]
    assert any("deliverables[0] must be a string" in p for p in local.structural_problems(b))

def test_non_string_scalar_field_is_rejected():
    b = sample()
    b["timeline"] = 12
    assert any("timeline must be a string" in p for p in local.structural_problems(b))

def test_list_of_blank_strings_has_no_usable_item():
    b = sample()
    b["objectives"] = ["", "  "]
    assert any("objectives has no non-blank item" in p for p in local.structural_problems(b))

def test_empty_constraints_list_is_allowed():
    b = sample()
    b["constraints"] = []
    assert local.structural_problems(b) == []

def test_blank_item_inside_list_is_reported_as_consistency_problem():
    b = sample()
    b["constraints"] = b["constraints"] + ["  "]
    assert any("blank item in constraints" in p for p in local.consistency_problems(b))

def test_surrounding_whitespace_in_list_item_is_reported():
    b = sample()
    b["objectives"][0] = " " + b["objectives"][0]
    assert any("surrounding whitespace" in p for p in local.consistency_problems(b))

def test_duplicate_requirement_ids_are_reported():
    b = sample()
    b["requirements"][1] = b["requirements"][0]
    _, consistency, _, _ = local.check_brief(b)
    assert [p for p in consistency if "duplicate requirement ID" in p] == ["duplicate requirement ID FR-01"]

def test_duplicate_deliverable_is_reported():
    b = sample()
    b["deliverables"].append(b["deliverables"][0])
    assert any("duplicate item in deliverables" in p for p in local.consistency_problems(b))

def test_requirement_id_gap_is_reported():
    b = sample()
    del b["requirements"][2]
    assert any("FR IDs are not sequential" in p for p in local.consistency_problems(b))

def test_missing_case_id_is_a_structural_problem():
    b = sample()
    del b["case_id"]
    structural, consistency, scope, _ = local.check_brief(b)
    assert structural and consistency == [] and scope == []

def test_wrong_case_id_is_a_consistency_problem():
    b = sample()
    b["case_id"] = "SYN-OTHER-001"
    assert any("case_id must be" in p for p in local.consistency_problems(b))

def test_invalid_json_is_reported(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    data, error = local.load_brief(bad)
    assert data is None and error.startswith("invalid JSON")

def test_top_level_array_is_rejected(tmp_path):
    bad = tmp_path / "list.json"
    bad.write_text("[]", encoding="utf-8")
    data, error = local.load_brief(bad)
    assert data is None and "JSON object" in error

def test_script_exits_zero_on_sample_brief():
    import subprocess
    import sys
    r = subprocess.run([sys.executable, str(ROOT / "validation" / "check_brief_local.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    assert "keyword heuristics" in r.stdout

def test_validate_brief_returns_field_problem_and_expected():
    b = sample()
    b["timeline"] = 12
    b["objectives"] = ["ok", None]
    errors = local.validate_brief(b)
    assert {e["field"] for e in errors} == {"timeline", "objectives[1]"}
    assert all(set(e) == {"field", "problem", "expected"} for e in errors)

def test_validate_brief_accepts_sample_and_rejects_non_object():
    assert local.validate_brief(sample()) == []
    assert local.validate_brief([1])[0]["field"] == "$"

def test_duplicate_requirement_id_reported_with_id():
    b = sample()
    b["requirements"] = b["requirements"] + ["FR-01: duplicate of the first identifier"]
    errors = local.validate_brief(b)
    assert [(e["field"], e["requirement_id"]) for e in errors] == [("requirements[15]", "FR-01")]

def test_reference_to_undefined_requirement_reported():
    b = sample()
    b["deliverables"] = b["deliverables"] + ["Module implementing FR-77"]
    errors = local.validate_brief(b)
    assert errors[0]["requirement_id"] == "FR-77" and errors[0]["field"] == "deliverables[8]"

def test_malformed_requirement_id_reported():
    b = sample()
    b["requirements"] = b["requirements"] + ["FR-1: id with one digit only"]
    assert any(e["problem"] == "requirement has no ID prefix" for e in local.validate_brief(b))

@pytest.mark.parametrize("brief", [{}, {"objectives": 5}, {"requirements": {"a": 1}}, {"budget": 3, "case_id": None}])
def test_malformed_briefs_never_raise(brief):
    assert local.validate_brief(brief)
    local.check_brief(brief)

def test_scope_check_does_not_treat_the_word_note_as_an_ocr_exclusion():
    b = sample()
    b["requirements"] = [r for r in b["requirements"] if "ocr" not in r.lower()]
    b["constraints"] = [c for c in b["constraints"] if "ocr" not in c.lower()]
    b["project_description"] = b["project_description"].replace("OCR", "scan")
    b["constraints"].append("Take note that OCR is supported for scanned pages")
    problems, _ = local.scope_findings(b)
    assert "OCR is mentioned without being excluded" in problems

def test_scope_check_flags_translation_sentence_without_exclusion():
    b = sample()
    b["constraints"] = [c for c in b["constraints"] if "ranslat" not in c]
    b["constraints"].append("Another note: translation is included")
    problems, _ = local.scope_findings(b)
    assert "translation is mentioned without being excluded" in problems

def test_ocr_mention_with_exclusion_elsewhere_does_not_hide_one_without():
    b = sample()
    b["constraints"].append("OCR will be applied to scanned pages")
    problems, _ = local.scope_findings(b)
    assert "OCR is mentioned without being excluded" in problems

def test_scope_check_accepts_exclusion_words():
    problems, _ = local.scope_findings(sample())
    assert problems == []


@pytest.mark.parametrize("sentence", [
    "OCR is not excluded from the project",
    "OCR is not outside the project scope",
    "OCR is never excluded from the prototype",
    "OCR isn't excluded from the project",
    "OCR is not out of scope",
    "OCR is not being excluded",
    "OCR is included, with no exclusion",
])
def test_negated_ocr_exclusion_is_flagged(sentence):
    b = sample()
    b["requirements"] = [r for r in b["requirements"] if "ocr" not in r.lower()]
    b["constraints"] = [c for c in b["constraints"] if "ocr" not in c.lower()]
    b["project_description"] = b["project_description"].replace("OCR", "scan")
    b["constraints"].append(sentence)
    problems, _ = local.scope_findings(b)
    assert "OCR is mentioned without being excluded" in problems


@pytest.mark.parametrize("sentence", [
    "Translation is not excluded from the project",
    "Translation is not outside the project scope",
    "Translation is not out of scope",
])
def test_negated_translation_exclusion_is_flagged(sentence):
    b = sample()
    b["constraints"] = [c for c in b["constraints"] if "ranslat" not in c]
    b["constraints"].append(sentence)
    problems, _ = local.scope_findings(b)
    assert "translation is mentioned without being excluded" in problems


@pytest.mark.parametrize("sentence", [
    "OCR is not supported",
    "OCR is excluded from the project",
    "OCR is out of scope",
    "OCR is outside the prototype scope",
])
def test_genuine_ocr_exclusions_are_still_accepted(sentence):
    assert local.is_exclusion(sentence)

