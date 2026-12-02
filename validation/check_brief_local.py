import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRIEF_PATH = ROOT / "brief" / "sample_brief.json"
EXPECTED_PATH = ROOT / "validation" / "expected_result.json"
ACTUAL_PATH = ROOT / "validation" / "actual_result.json"

REQUIRED_STR = ("case_id", "client_name", "project_title", "project_description", "timeline")
REQUIRED_LIST = ("objectives", "requirements", "deliverables")
OPTIONAL_LIST = ("constraints",)

ID_DEFINITION = re.compile(r"^((?:FR|NFR)-\d{2}):\s")
ID_REFERENCE = re.compile(r"\b(?:FR|NFR)-\d+\b")

CASE_ID = "SYN-YOUSEF-001"
PROJECT_TITLE = "AI Arabic Document Summarization Assistant"

FORMAT_TERMS = ("pdf", "txt")
DIALECT_TERMS = ("modern standard arabic", "egyptian arabic", "general saudi arabic")
APPROVED_TOPIC_TERMS = {
    "hierarchical summarization": ("hierarchical",),
    "RTL handling": ("rtl", "right-to-left"),
    "Unicode handling": ("unicode", "utf-8"),
    "segmentation": ("segment", "chunk"),
    "source references": ("source page", "source segment", "source reference"),
    "names/dates/numbers preservation": ("names, dates", "numerical values", "numerical information"),
    "error handling": ("error",),
    "grounding / hallucination prevention": ("grounded", "unsupported facts", "absent from the source"),
}

def load_brief(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON: {exc}"
    if not isinstance(data, dict):
        return None, "top level must be a JSON object"
    return data, None

def _error(field, problem, expected):
    return {"field": field, "problem": problem, "expected": expected}

def structural_errors(brief):
    errors = []
    for k in REQUIRED_STR:
        if k not in brief:
            errors.append(_error(k, f"missing required field: {k}", "non-blank string"))
        elif not isinstance(brief[k], str):
            errors.append(_error(k, f"{k} must be a string, got {type(brief[k]).__name__}", "string"))
        elif not brief[k].strip():
            errors.append(_error(k, f"{k} is blank", "non-blank string"))
    for k in REQUIRED_LIST + OPTIONAL_LIST:
        if k not in brief:
            if k in REQUIRED_LIST:
                errors.append(_error(k, f"missing required field: {k}", "list of strings"))
            continue
        if not isinstance(brief[k], list):
            errors.append(_error(k, f"{k} must be a list of strings, got {type(brief[k]).__name__}", "list of strings"))
            continue
        for i, item in enumerate(brief[k]):
            if not isinstance(item, str):
                errors.append(_error(f"{k}[{i}]", f"{k}[{i}] must be a string, got {type(item).__name__}", "string"))
    for k in REQUIRED_LIST:
        if isinstance(brief.get(k), list) and all(isinstance(x, str) for x in brief[k]):
            if not any(x.strip() for x in brief[k]):
                errors.append(_error(k, f"{k} has no non-blank item", "at least one non-blank string"))
    if "budget" in brief and brief["budget"] is not None and not isinstance(brief["budget"], str):
        errors.append(_error("budget", f"budget must be a string or null, got {type(brief['budget']).__name__}", "string or null"))
    return errors

def structural_problems(brief):
    return [e["problem"] for e in structural_errors(brief)]

def reference_errors(brief):
    reqs = brief.get("requirements")
    if not isinstance(reqs, list) or not all(isinstance(r, str) for r in reqs):
        return []
    defined = set()
    errors = []
    for i, r in enumerate(reqs):
        m = ID_DEFINITION.match(r.strip())
        if not m:
            errors.append(dict(_error(f"requirements[{i}]", "requirement has no ID prefix", "'FR-NN: ' or 'NFR-NN: ' prefix"), requirement_id=None))
            continue
        if m.group(1) in defined:
            errors.append(dict(_error(f"requirements[{i}]", f"duplicate requirement ID {m.group(1)}", "unique ID"), requirement_id=m.group(1)))
        defined.add(m.group(1))
    for k in ("objectives", "constraints", "deliverables"):
        items = brief.get(k)
        if not isinstance(items, list):
            continue
        for i, x in enumerate(items):
            for ref in ID_REFERENCE.findall(x) if isinstance(x, str) else []:
                if ref not in defined:
                    errors.append(dict(_error(f"{k}[{i}]", f"references undefined requirement {ref}", "an ID defined in requirements"), requirement_id=ref))
    return errors

def validate_brief(brief):
    if not isinstance(brief, dict):
        return [_error("$", "top level must be a JSON object", "object")]
    errors = structural_errors(brief)
    if not errors:
        errors += reference_errors(brief)
    return errors

def consistency_problems(brief):
    problems = []
    if brief.get("case_id") != CASE_ID:
        problems.append(f"case_id must be {CASE_ID}")
    if brief.get("project_title") != PROJECT_TITLE:
        problems.append("project_title does not match the approved project")
    for k in ("objectives", "requirements", "constraints", "deliverables"):
        items = brief.get(k)
        if not isinstance(items, list) or not all(isinstance(x, str) for x in items):
            continue
        for i, x in enumerate(items):
            if x != x.strip():
                problems.append(f"{k}[{i}] has surrounding whitespace")
            if not x.strip():
                problems.append(f"blank item in {k}[{i}]")
        normalized = [re.sub(r"\s+", " ", x.strip().lower()) for x in items]
        for dup in {n for n in normalized if normalized.count(n) > 1}:
            problems.append(f"duplicate item in {k}: {dup[:60]}")
    reqs = brief.get("requirements", [])
    if isinstance(reqs, list) and all(isinstance(r, str) for r in reqs):
        ids = list(dict.fromkeys(r.split(":", 1)[0].strip() for r in reqs if ":" in r))
        fr = [i for i in ids if i.startswith("FR-")]
        nfr = [i for i in ids if i.startswith("NFR-")]
        if fr != [f"FR-{n:02d}" for n in range(1, len(fr) + 1)]:
            problems.append("FR IDs are not sequential from FR-01")
        if nfr != [f"NFR-{n:02d}" for n in range(1, len(nfr) + 1)]:
            problems.append("NFR IDs are not sequential from NFR-01")
        for r in reqs:
            if len(r.strip()) < 20:
                problems.append(f"requirement too short to be testable: {r.strip()[:40]}")
    return problems

EXCLUSION_WORDS = re.compile(r"\b(exclu\w*|outside|reject\w*|out of scope|not)\b")
NEGATED_EXCLUSION = re.compile(r"\b(?:not|no|never|without|\w+n't)\s+(?:\w+\s+)?(?:exclu\w*|outside|reject\w*|out of)\b")

def is_exclusion(sentence):
    s = sentence.lower()
    return not NEGATED_EXCLUSION.search(s) and bool(EXCLUSION_WORDS.search(s))

def scope_findings(brief):
    problems = []
    notes = []
    text = json.dumps(brief, ensure_ascii=False).lower()
    for term in FORMAT_TERMS + DIALECT_TERMS + ("hierarchical",):
        if term not in text:
            problems.append(f"approved scope term missing: {term}")
    if "all arabic dialects" in text and "not claimed" not in text:
        problems.append("overclaims dialect support")
    for term in ("docx", "html", "markdown", "odt"):
        if term in text:
            notes.append(f"mentions unapproved format term: {term}")
    ocr_mentions = [m for m in re.findall(r"[^.\n]*ocr[^.\n]*", text)]
    if any(not is_exclusion(m) for m in ocr_mentions):
        problems.append("OCR is mentioned without being excluded")
    for m in re.findall(r"[^.\n]*translat[^.\n]*", text):
        if not is_exclusion(m):
            problems.append("translation is mentioned without being excluded")
            break
    for topic, terms in APPROVED_TOPIC_TERMS.items():
        if not any(t in text for t in terms):
            notes.append(f"topic not clearly covered: {topic}")
    return problems, notes

def record_problems():
    problems = []
    exp = json.loads(EXPECTED_PATH.read_text(encoding="utf-8"))
    act = json.loads(ACTUAL_PATH.read_text(encoding="utf-8"))
    if len(exp["checks"]) != 8:
        problems.append("expected result must list 8 checks")
    if act["validation_status"] != "NOT_RUN" or act["execution_status"] != "PENDING_APPROVAL" or act["score"] is not None:
        problems.append("actual result is not marked pending")
    return problems

def check_brief(brief):
    structural = structural_problems(brief)
    consistency = [] if structural else consistency_problems(brief) + [e["problem"] for e in reference_errors(brief)]
    scope, notes = ([], []) if structural else scope_findings(brief)
    return structural, consistency, scope, notes

if __name__ == "__main__":
    brief, error = load_brief(BRIEF_PATH)
    if error:
        print(f"STRUCTURAL: {error}")
        sys.exit(1)
    structural, consistency, scope, notes = check_brief(brief)
    records = record_problems()
    for label, items in (("STRUCTURAL", structural), ("CONSISTENCY", consistency), ("SCOPE", scope), ("RECORDS", records)):
        for item in items:
            print(f"{label}: {item}")
    for note in notes:
        print(f"SCOPE NOTE (heuristic): {note}")
    if structural or consistency or scope or records:
        sys.exit(1)
    print("All local checks passed (offline, not the official validator). Scope checks are keyword heuristics, not semantic understanding.")

