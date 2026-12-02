import copy
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_brief_local as local
import emulate_validator_offline as emulator

ROOT = local.ROOT
OUT = ROOT / "validation" / "local_results.json"

def invalid_variants(base):
    cases = {}
    b = copy.deepcopy(base); del b["objectives"]; cases["missing_objectives"] = b
    b = copy.deepcopy(base); b["timeline"] = 12; cases["timeline_integer"] = b
    b = copy.deepcopy(base); b["requirements"] = "FR-01: text"; cases["requirements_string"] = b
    b = copy.deepcopy(base); b["deliverables"] = [{"x": 1}]; cases["deliverable_object"] = b
    b = copy.deepcopy(base); b["client_name"] = "   "; cases["client_name_blank"] = b
    b = copy.deepcopy(base); b["requirements"].append("FR-01: duplicate identifier here"); cases["duplicate_id"] = b
    return cases

def main():
    brief, error = local.load_brief(local.BRIEF_PATH)
    result = {
        "record_type": "LOCAL_RESULTS",
        "note": "Offline runs only. Not an API result. validation/actual_result.json is unchanged.",
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "commands": ["python validation/check_brief_local.py", "python validation/emulate_validator_offline.py", "python validation/record_local_results.py"],
        "sample_brief": {
            "local_validator": {"errors": local.validate_brief(brief), "scope_and_consistency": [list(x) for x in local.check_brief(brief)[1:]]},
        },
        "invalid_briefs": {},
        "emulator": {},
    }
    status, score, checks, errors, warnings = emulator.run(brief)
    result["emulator"]["sample_brief"] = {"status": status, "score": score, "checks": dict(checks), "errors": errors, "warnings": warnings}
    status, score, checks, errors, warnings = emulator.run(brief, simulate_loss=True)
    result["emulator"]["sample_brief_simulated_loss"] = {"status": status, "score": score, "errors": errors, "warnings": warnings}
    for name, variant in invalid_variants(brief).items():
        result["invalid_briefs"][name] = local.validate_brief(variant) or [{"problem": "no structural error", "consistency": local.check_brief(variant)[1]}]
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")

if __name__ == "__main__":
    main()

