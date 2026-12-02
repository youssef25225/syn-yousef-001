import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from summ_validation.ingestion import load_document

DATA = ROOT / "data" / "synthetic"

META = {
    "doc1_msa_admin_report": {
        "id": "DOC-01", "variety": "MSA", "type": "administrative report",
        "entities": ["شركة وادي النور للخدمات اللوجستية", "عمرو عبد العزيز"],
        "values": ["28 مارس 2026", "182,400", "94.6", "1,250,000", "96,800,000", "11,300,000"],
        "purpose": "Formal MSA report with several headed sections and figures spread across sections.",
    },
    "doc2_egyptian_meeting": {
        "id": "DOC-02", "variety": "Egyptian Arabic", "type": "internal meeting report",
        "entities": ["شركة السلام للتجارة والتوزيع", "كريم الشاذلي", "منى حلمي"],
        "values": ["14 أبريل 2026", "4,750,000", "320,000", "1,850", "612,000", "95,000", "12:45", "217"],
        "purpose": "Colloquial Egyptian meeting minutes with decisions and tasks assigned to named people.",
    },
    "doc3_saudi_ops_update": {
        "id": "DOC-03", "variety": "General Saudi Arabic", "type": "operations update",
        "entities": ["شركة مسارات الخليج للتقنية", "فهد العتيبي", "نورة القحطاني", "عبدالله الدوسري"],
        "values": ["8 يناير 2026", "15 فبراير 2026", "1,780,000", "2,300,000", "520,000", "18,000"],
        "purpose": "Everyday Gulf-flavoured operational report with decisions, dates and amounts.",
    },
    "doc4_mixed_branches_memo": {
        "id": "DOC-04", "variety": "Mixed (MSA with Egyptian and Saudi expressions)", "type": "inter-branch memo",
        "entities": ["مجموعة درة الصحراء القابضة", "هشام رضوان", "متعب الحربي"],
        "values": ["7 مايو 2026", "1 يونيو 2026", "25 يونيو 2026", "14,300", "9,850"],
        "purpose": "One document mixing writing styles within the same paragraphs.",
    },
    "doc5_long_annual_report": {
        "id": "DOC-05", "variety": "MSA", "type": "long annual report",
        "entities": ["شركة الريان للاتصالات", "سارة المهيري"],
        "values": ["3,200,000", "48,200", "2,650,000", "340,000", "405,000", "1,175,000", "8,350,000", "27,950", "12 فبراير 2026"],
        "purpose": "Long multi-page document with cross-referenced sections for long-document handling.",
    },
}

def section_count(text):
    headings = re.findall(r"^القسم ", text, flags=re.M)
    if headings:
        return len(headings), "headings starting with 'القسم'"
    blocks = [b for b in re.split(r"\n\s*\n", text) if b.strip()]
    return len(blocks), "blank-line separated blocks"

def build():
    docs = []
    for stem, m in META.items():
        txt = load_document(DATA / f"{stem}.txt")
        pdf = load_document(DATA / f"{stem}.pdf")
        sections, basis = section_count(txt.text)
        docs.append({
            "document_id": m["id"],
            "files": {"txt": f"{stem}.txt", "pdf": f"{stem}.pdf"},
            "language_variety": m["variety"],
            "document_type": m["type"],
            "word_count_txt": len(txt.text.split()),
            "pdf_pages": len(pdf.pages),
            "section_count": sections,
            "section_basis": basis,
            "expected_entities": m["entities"],
            "expected_dates_and_numbers": m["values"],
            "test_purpose": m["purpose"],
        })
    return {"synthetic": True, "documents": docs}

if __name__ == "__main__":
    out = DATA / "manifest.json"
    out.write_text(json.dumps(build(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}")

