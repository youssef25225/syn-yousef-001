import json
import re
from pathlib import Path

import pytest
from pypdf import PdfReader

from tests.helpers import LENGTH_RATIO_BOUNDS, canon, is_date, norm, pdf_contains, txt_contains

DATA = Path(__file__).resolve().parent.parent / "data" / "synthetic"
STEMS = [
    "doc1_msa_admin_report",
    "doc2_egyptian_meeting",
    "doc3_saudi_ops_update",
    "doc4_mixed_branches_memo",
    "doc5_long_annual_report",
]

MANIFEST = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
FACTS = {
    e["files"]["txt"].removesuffix(".txt"): e["expected_entities"] + e["expected_dates_and_numbers"]
    for e in MANIFEST["documents"]
}

def txt(stem):
    return (DATA / f"{stem}.txt").read_text(encoding="utf-8")

def pdf_text(stem):
    return " ".join(p.extract_text() or "" for p in PdfReader(str(DATA / f"{stem}.pdf")).pages)

@pytest.mark.parametrize("stem", STEMS)
def test_txt_and_pdf_exist_for_each_document(stem):
    assert (DATA / f"{stem}.txt").is_file()
    assert (DATA / f"{stem}.pdf").is_file()

@pytest.mark.parametrize("stem", STEMS)
def test_txt_is_utf8_arabic_and_long_enough(stem):
    t = txt(stem)
    arabic = len(re.findall(r"[؀-ۿ]", t))
    assert arabic / len(t) > 0.6
    assert len(t.split()) >= 250

def test_long_document_is_clearly_longer_and_sectioned():
    assert len(txt("doc5_long_annual_report").split()) > 2 * len(txt("doc1_msa_admin_report").split())
    assert len(re.findall(r"^القسم ", txt("doc5_long_annual_report"), flags=re.M)) >= 10

@pytest.mark.parametrize("stem", STEMS)
def test_pdf_has_extractable_text_layer_without_ocr(stem):
    reader = PdfReader(str(DATA / f"{stem}.pdf"))
    assert len(reader.pages) >= 1
    assert len(canon(pdf_text(stem))) > 1000

@pytest.mark.parametrize("stem", STEMS)
def test_pdf_text_has_same_length_as_txt_after_normalisation(stem):
    ratio = len(canon(pdf_text(stem))) / len(canon(txt(stem)))
    assert LENGTH_RATIO_BOUNDS[0] < ratio < LENGTH_RATIO_BOUNDS[1]

@pytest.mark.parametrize("stem", STEMS)
def test_key_facts_survive_in_both_txt_and_pdf(stem):
    t, p = txt(stem), pdf_text(stem)
    for fact in FACTS[stem]:
        assert txt_contains(fact, t), fact
        assert pdf_contains(fact, p), fact

def test_every_manifest_fact_is_covered_including_dates():
    assert set(FACTS) == set(STEMS)
    for e in MANIFEST["documents"]:
        stem = e["files"]["txt"].removesuffix(".txt")
        assert FACTS[stem] == e["expected_entities"] + e["expected_dates_and_numbers"]
    assert any(is_date(f) for facts in FACTS.values() for f in facts)

@pytest.mark.parametrize("stem", STEMS)
def test_pdf_numbers_and_names_keep_their_spacing(stem):
    p = norm(pdf_text(stem))
    for fact in FACTS[stem]:
        if not is_date(fact):
            assert norm(fact) in p, fact

def test_pdf_date_digits_are_intact_even_when_spaces_are_lost():
    for stem in STEMS:
        p = canon(pdf_text(stem))
        for fact in FACTS[stem]:
            if is_date(fact):
                assert canon(fact) in p, fact

def test_no_latin_personal_data_patterns():
    for stem in STEMS:
        t = txt(stem)
        assert not re.search(r"[\w.]+@[\w.]+", t)
        assert not re.search(r"https?://", t)

