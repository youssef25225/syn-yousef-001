import json

from tests.helpers import ROOT, load_module

record = load_module("record_local_results", "validation/record_local_results.py")
local = load_module("check_brief_local_for_record", "validation/check_brief_local.py")

def test_every_invalid_variant_is_rejected_by_the_local_validator():
    base = json.loads((ROOT / "brief" / "sample_brief.json").read_text(encoding="utf-8"))
    for name, variant in record.invalid_variants(base).items():
        assert local.validate_brief(variant), name

def test_recorded_results_are_marked_offline_and_match_a_fresh_run(tmp_path, monkeypatch):
    monkeypatch.setattr(record, "OUT", tmp_path / "r.json")
    record.main()
    fresh = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    saved = json.loads((ROOT / "validation" / "local_results.json").read_text(encoding="utf-8"))
    fresh.pop("generated_at"); saved.pop("generated_at")
    assert fresh == saved
    assert "Not an API result" in saved["note"]

