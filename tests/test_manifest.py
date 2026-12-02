import json

import pytest

from summ_validation.ingestion import load_document
from tests.helpers import load_module
from tests.helpers import pdf_contains, txt_contains
from tests.test_dataset import DATA, STEMS

build_manifest = load_module("build_manifest", "validation/build_manifest.py")
MANIFEST = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
ENTRIES = {e["files"]["txt"].removesuffix(".txt"): e for e in MANIFEST["documents"]}

def test_manifest_is_up_to_date_with_the_files():
    assert build_manifest.build() == MANIFEST

def test_manifest_lists_each_dataset_document_once():
    assert sorted(ENTRIES) == sorted(STEMS)
    assert len({e["document_id"] for e in MANIFEST["documents"]}) == len(STEMS)

@pytest.mark.parametrize("stem", STEMS)
def test_manifest_files_exist_and_counts_match(stem):
    e = ENTRIES[stem]
    txt = load_document(DATA / e["files"]["txt"])
    pdf = load_document(DATA / e["files"]["pdf"])
    assert e["word_count_txt"] == len(txt.text.split())
    assert e["pdf_pages"] == len(pdf.pages)

@pytest.mark.parametrize("stem", STEMS)
def test_expected_entities_and_values_are_in_txt_and_pdf(stem):
    e = ENTRIES[stem]
    txt = load_document(DATA / e["files"]["txt"]).text
    pdf = load_document(DATA / e["files"]["pdf"]).text
    for item in e["expected_entities"] + e["expected_dates_and_numbers"]:
        assert txt_contains(item, txt), item
        assert pdf_contains(item, pdf), item

