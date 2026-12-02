import pytest
from pypdf import PdfWriter

from summ_validation.ingestion import IngestionError, load_document, read_pdf, read_txt
from tests.helpers import LENGTH_RATIO_BOUNDS, canon, pdf_contains
from tests.test_dataset import DATA, FACTS, STEMS, txt

@pytest.mark.parametrize("stem", STEMS)
def test_txt_round_trips_source_text_exactly(stem):
    doc = load_document(DATA / f"{stem}.txt")
    assert doc.format == "txt"
    assert doc.text == txt(stem).replace("\r\n", "\n")

@pytest.mark.parametrize("stem", STEMS)
def test_pdf_extraction_matches_txt_after_normalisation(stem):
    doc = load_document(DATA / f"{stem}.pdf")
    assert doc.format == "pdf"
    extracted, source = canon(doc.text), canon(txt(stem))
    assert LENGTH_RATIO_BOUNDS[0] < len(extracted) / len(source) < LENGTH_RATIO_BOUNDS[1]
    for fact in FACTS[stem]:
        assert pdf_contains(fact, doc.text), fact

def test_pdf_pages_are_numbered_from_one_and_multi_page():
    doc = load_document(DATA / "doc5_long_annual_report.pdf")
    assert [p.number for p in doc.pages] == [1, 2, 3, 4]
    assert all(p.text.strip() for p in doc.pages)

def test_page_reference_points_to_page_containing_text():
    doc = load_document(DATA / "doc5_long_annual_report.pdf")
    last = canon("اجتماع اللجنة التنفيذية المشار إليه في القسم الخامس")
    assert last in canon(txt("doc5_long_annual_report"))
    assert last in canon(doc.pages[-1].text)
    assert last not in canon(doc.pages[0].text)

def test_txt_keeps_paragraph_breaks_and_normalises_newlines(tmp_path):
    f = tmp_path / "a.txt"
    f.write_bytes("فقرة أولى\r\n\r\nفقرة ثانية\rثالثة".encode("utf-8"))
    assert read_txt(f).text == "فقرة أولى\n\nفقرة ثانية\nثالثة"

def test_txt_utf8_bom_is_removed(tmp_path):
    f = tmp_path / "a.txt"
    f.write_bytes(b"\xef\xbb\xbf" + "مرحبا".encode("utf-8"))
    assert read_txt(f).text == "مرحبا"

def test_empty_and_whitespace_txt_rejected(tmp_path):
    for content in (b"", b" \n\t\n"):
        f = tmp_path / "e.txt"
        f.write_bytes(content)
        with pytest.raises(IngestionError) as exc:
            read_txt(f)
        assert exc.value.step == "extract"

def test_non_utf8_txt_rejected_with_offset(tmp_path):
    f = tmp_path / "w.txt"
    f.write_bytes("مرحبا".encode("cp1256"))
    with pytest.raises(IngestionError) as exc:
        read_txt(f)
    assert exc.value.step == "decode" and "UTF-8" in str(exc.value)

@pytest.mark.parametrize("name", ["a.docx", "a.png", "a", "a.html"])
def test_unsupported_format_rejected(tmp_path, name):
    f = tmp_path / name
    f.write_text("x")
    with pytest.raises(IngestionError) as exc:
        load_document(f)
    assert exc.value.step == "format"

def test_missing_file_rejected(tmp_path):
    with pytest.raises(IngestionError) as exc:
        load_document(tmp_path / "none.txt")
    assert exc.value.step == "read"

def test_pdf_without_text_layer_rejected(tmp_path):
    f = tmp_path / "blank.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with f.open("wb") as fh:
        writer.write(fh)
    with pytest.raises(IngestionError) as exc:
        read_pdf(f)
    assert exc.value.step == "extract" and "OCR" in str(exc.value)

@pytest.mark.parametrize("content", [b"", b"not a pdf at all", b"%PDF-1.4\n1 0 obj\n<<>>\n"])
def test_malformed_pdf_rejected_without_unhandled_exception(tmp_path, content):
    f = tmp_path / "bad.pdf"
    f.write_bytes(content)
    with pytest.raises(IngestionError) as exc:
        load_document(f)
    assert exc.value.step in ("parse", "read")

def test_truncated_real_pdf_rejected(tmp_path):
    data = (DATA / "doc1_msa_admin_report.pdf").read_bytes()
    f = tmp_path / "cut.pdf"
    f.write_bytes(data[: len(data) // 3])
    with pytest.raises(IngestionError):
        load_document(f)

