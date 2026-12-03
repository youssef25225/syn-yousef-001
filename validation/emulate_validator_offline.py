import json
from pathlib import Path

REQUIRED_STR = ("case_id", "client_name", "project_title", "project_description", "timeline")
LIST_FIELDS = ("objectives", "requirements", "constraints", "deliverables")

ASSUMPTIONS = [
    "Client will provide timely access to necessary knowledge base source files and systems.",
    "Project delivery is bound strictly to the defined timeline and specified constraints.",
    "Scope additions outside listed deliverables require formal review and approval.",
]

def clean(xs):
    return [x.strip() for x in xs if x and x.strip()]

def run_with_package(b, simulate_loss=False):
    b = dict(b)
    for k in REQUIRED_STR:
        b[k] = b[k].strip()
    for k in LIST_FIELDS:
        b[k] = clean(b.get(k, []))
    budget = (b.get("budget") or "").strip() or None

    pkg = {
        "project_overview": f'{b["project_title"]} for {b["client_name"]}: {b["project_description"]}',
        "objectives": list(b["objectives"]),
        "requirements": list(b["requirements"][:-1] if simulate_loss and b["requirements"] else b["requirements"]),
        "constraints": list(b["constraints"]),
        "deliverables": list(b["deliverables"]),
        "timeline": b["timeline"],
        "budget": budget,
    }
    pkg["scope"] = [f"Deliverable: {d}" for d in pkg["deliverables"]] + [
        f"Functional Scope: {r}" for r in pkg["requirements"]
    ]
    pkg["assumptions"] = list(ASSUMPTIONS)

    checks = []
    checks.append((
        "required_fields_presence",
        all(b[k] for k in REQUIRED_STR)
        and bool(pkg["project_overview"].strip())
        and bool(pkg["timeline"].strip()),
    ))
    checks.append(("objectives_not_empty", bool(b["objectives"] and pkg["objectives"])))
    checks.append(("requirements_not_empty", bool(b["requirements"] and pkg["requirements"])))
    checks.append(("deliverables_not_empty", bool(b["deliverables"] and pkg["deliverables"])))
    checks.append((
        "requirements_coverage",
        {r.strip() for r in b["requirements"]} <= {r.strip() for r in pkg["requirements"]},
    ))
    checks.append((
        "deliverables_coverage",
        {d.strip() for d in b["deliverables"]} <= {d.strip() for d in pkg["deliverables"]},
    ))
    checks.append((
        "project_details_consistency",
        b["project_title"] in pkg["project_overview"]
        and b["timeline"].strip() == pkg["timeline"].strip()
        and (b.get("budget") or "").strip() == (pkg["budget"] or "").strip(),
    ))
    checks.append((
        "no_information_loss",
        {o.strip() for o in b["objectives"]} <= {o.strip() for o in pkg["objectives"]}
        and {c.strip() for c in b["constraints"]} <= {c.strip() for c in pkg["constraints"]},
    ))

    warnings = []
    if not budget:
        warnings.append("Budget is unspecified in the project brief.")
    if not b["constraints"]:
        warnings.append("No explicit constraints were defined in the project brief.")

    passed = sum(1 for _, p in checks if p)
    score = int(round(passed / len(checks) * 100)) if checks else 0
    errors = [n for n, p in checks if not p]
    status = "PASS" if not errors and score == 100 else "FAIL"
    return status, score, checks, errors, warnings, pkg


def run(b, simulate_loss=False):
    """Preserve the public validation result while exposing package output for parity checks."""
    return run_with_package(b, simulate_loss=simulate_loss)[:5]

if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    st, sc, c, e, w = run(json.loads((root / "brief" / "sample_brief.json").read_text(encoding="utf-8")))
    print("OFFLINE EMULATION (not the real API):", st, sc, f"{sum(p for _, p in c)}/{len(c)} checks", "errors:", e, "warnings:", w)

