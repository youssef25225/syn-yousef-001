import copy
import datetime
import importlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_brief_local as local
import emulate_validator_offline as emulator

OUT = local.ROOT / "validation" / "emulator_parity.json"

def mutations(base):
    def with_(**changes):
        b = copy.deepcopy(base)
        for k, v in changes.items():
            if v is None:
                b.pop(k, None)
            else:
                b[k] = v
        return b
    return {
        "sample": with_(),
        "budget_removed": with_(budget=None),
        "budget_empty": with_(budget=""),
        "budget_whitespace": with_(budget="   "),
        "constraints_removed": with_(constraints=None),
        "constraints_empty_list": with_(constraints=[]),
        "constraints_only_blank_items": with_(constraints=["", "  "]),
        "budget_and_constraints_removed": with_(budget=None, constraints=None),
        "padded_strings": with_(client_name="  " + base["client_name"] + "  ", timeline="  " + base["timeline"] + " "),
        "blank_items_in_lists": with_(objectives=base["objectives"] + ["", "  "], deliverables=["  "] + base["deliverables"]),
        "duplicate_requirement": with_(requirements=base["requirements"] + [base["requirements"][0]]),
        "single_requirement": with_(requirements=base["requirements"][:1]),
        "single_requirement_padded": with_(requirements=["  " + base["requirements"][0] + "  "]),
        "arabic_content": with_(client_name="عميل تجريبي", project_description="وصف عربي للمشروع", requirements=["متطلب واحد"], budget="٤٥٬٠٠٠ دولار"),
    }

def schema_rejections(base):
    cases = {}
    for field in ("case_id", "client_name", "project_title", "project_description", "timeline", "objectives", "requirements", "deliverables"):
        b = copy.deepcopy(base); del b[field]; cases[f"missing_{field}"] = b
    b = copy.deepcopy(base); b["timeline"] = "   "; cases["blank_timeline"] = b
    b = copy.deepcopy(base); b["objectives"] = ["  "]; cases["objectives_only_blank"] = b
    b = copy.deepcopy(base); b["requirements"] = "FR-01: x"; cases["requirements_string"] = b
    b = copy.deepcopy(base); b["timeline"] = 12; cases["timeline_integer"] = b
    return cases

def original_run(original, brief, loss):
    brief_model = original.schemas.ProjectBrief(**brief)
    package = original.package_generator.generate_package(brief_model, simulate_loss=loss)
    status, score, report = original.validator.validate_brief_and_package(brief_model, package)
    return {
        "status": status,
        "score": score,
        "checks": [(c.name, c.passed) for c in report.checks],
        "failed_checks": [c.name for c in report.checks if not c.passed],
        "error_count": len(report.errors),
        "warnings": list(report.warnings),
        "package": package.model_dump(),
    }

def emulator_run(brief, loss):
    status, score, checks, errors, warnings, package = emulator.run_with_package(brief, simulate_loss=loss)
    return {"status": status, "score": score, "checks": list(checks), "failed_checks": errors, "error_count": len(errors), "warnings": warnings, "package": package}

def compare(original_result, emulated):
    keys = ("status", "score", "checks", "failed_checks", "error_count", "warnings", "package")
    if any(key not in original_result or key not in emulated for key in keys):
        return False
    return all(
        original_result[key] == emulated[key]
        if key not in ("checks",)
        else [tuple(c) for c in emulated[key]] == [tuple(c) for c in original_result[key]]
        for key in keys
    )

def main(original_dir):
    sys.path.insert(0, str(Path(original_dir)))
    original = type("Original", (), {})()
    original.schemas = importlib.import_module("app.schemas")
    original.package_generator = importlib.import_module("app.package_generator")
    original.validator = importlib.import_module("app.validator")
    base, _ = local.load_brief(local.BRIEF_PATH)
    comparisons = []
    for name, brief in mutations(base).items():
        for loss in (False, True):
            o = original_run(original, brief, loss)
            e = emulator_run(brief, loss)
            comparisons.append({"case": name, "simulate_loss": loss, "match": compare(o, e), "package_match": o["package"] == e["package"], "original": {k: o[k] for k in ("status", "score", "failed_checks", "error_count", "warnings")}})
    rejections = []
    for name, brief in schema_rejections(base).items():
        try:
            original.schemas.ProjectBrief(**brief)
            original_outcome = "accepted"
        except Exception:
            original_outcome = "rejected"
        try:
            emulator.run(brief)
            emulator_outcome = "accepted"
        except Exception as exc:
            emulator_outcome = f"raised {type(exc).__name__}"
        rejections.append({"case": name, "original": original_outcome, "emulator": emulator_outcome})
    record = {
        "record_type": "EMULATOR_PARITY",
        "note": "Offline. The original source (main.py, schemas.py, package_generator.py, sample_data.py, validator.py) was pasted by the repository owner and is not stored here; this check imports only schemas.py, package_generator.py and validator.py. Run with the path to a directory containing app/schemas.py, app/package_generator.py, app/validator.py.",
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "command": "python validation/check_emulator_parity.py <original_dir>",
        "compared": len(comparisons),
        "matched": sum(c["match"] for c in comparisons),
        "comparisons": comparisons,
        "schema_rejection_cases": rejections,
        "documented_difference": "The original rejects these inputs with HTTP 422 before any check runs; the emulator does not model request schema validation.",
    }
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{record['matched']}/{record['compared']} comparisons match")
    return record

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) == 2 else sys.exit("usage: python validation/check_emulator_parity.py <original_dir>"))

