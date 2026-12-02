import json
import re

from tests.helpers import load_brief, load_module

local = load_module("check_brief_local", "validation/check_brief_local.py")

def text_of(b):
    return json.dumps(b, ensure_ascii=False).lower()

def test_sample_brief_passes_scope_heuristics():
    problems, _ = local.scope_findings(load_brief())
    assert problems == []

def test_only_pdf_and_txt_are_named_as_formats():
    t = text_of(load_brief())
    assert "pdf" in t and "txt" in t
    for other in ("docx", "html", "markdown", "odt", "rtf"):
        assert other not in t

def test_the_three_approved_arabic_varieties_are_named():
    t = text_of(load_brief())
    for v in ("modern standard arabic", "egyptian arabic", "general saudi arabic"):
        assert v in t

def test_no_other_dialect_is_named():
    t = text_of(load_brief())
    for other in ("levantine", "gulf arabic", "maghrebi", "moroccan", "iraqi", "sudanese", "yemeni", "emirati"):
        assert other not in t

def test_dialect_support_is_explicitly_not_overclaimed():
    t = text_of(load_brief())
    assert "all arabic dialects is not claimed" in t

def test_hierarchical_summarization_is_the_approach():
    b = load_brief()
    assert any("hierarchical" in r.lower() for r in b["requirements"])
    assert any("hierarchical" in o.lower() for o in b["objectives"])

def test_ocr_appears_only_as_an_exclusion():
    b = load_brief()
    mentions = [x for k in ("requirements", "constraints", "project_description") for x in
                (b[k] if isinstance(b[k], list) else [b[k]]) if "ocr" in x.lower()]
    assert mentions
    for m in mentions:
        assert local.EXCLUSION_WORDS.search(m.lower()), m

def test_translation_appears_only_as_an_exclusion():
    b = load_brief()
    mentions = [c for c in b["constraints"] if "translat" in c.lower()]
    assert mentions and all(local.EXCLUSION_WORDS.search(c.lower()) for c in mentions)
    assert not any("translat" in r.lower() for r in b["requirements"])

def test_scope_check_flags_overclaimed_dialect_support():
    b = load_brief()
    b["constraints"] = ["Support for all Arabic dialects."]
    problems, _ = local.scope_findings(b)
    assert any("overclaims" in p for p in problems)

def test_scope_check_flags_missing_approved_term():
    b = load_brief()
    b["requirements"] = [r.replace("Egyptian Arabic", "Arabic") for r in b["requirements"]]
    b["objectives"] = [o.replace("Egyptian Arabic", "Arabic") for o in b["objectives"]]
    b["constraints"] = [c.replace("Egyptian Arabic", "Arabic") for c in b["constraints"]]
    b["project_description"] = b["project_description"].replace("Egyptian Arabic", "Arabic")
    b["deliverables"] = [d.replace("Egyptian Arabic", "Arabic") for d in b["deliverables"]]
    problems, _ = local.scope_findings(b)
    assert any("egyptian arabic" in p for p in problems)

def test_synthetic_only_is_stated_in_constraints():
    assert any("synthetic" in c.lower() for c in load_brief()["constraints"])

def test_limits_are_left_undefined():
    b = load_brief()
    assert any("limits will be defined during implementation" in c for c in b["constraints"])
    t = text_of(b)
    assert not re.search(r"\b\d+\s*(mb|kb|gb|tokens)\b", t)

