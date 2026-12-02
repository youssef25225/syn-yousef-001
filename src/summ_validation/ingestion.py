from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

SUPPORTED_SUFFIXES = (".pdf", ".txt")


class IngestionError(Exception):
    def __init__(self, step: str, path: Path, message: str) -> None:
        super().__init__(f"[{step}] {path.name}: {message}")
        self.step = step
        self.path = path
        self.message = message


@dataclass(frozen=True)
class Page:
    number: int
    text: str


@dataclass(frozen=True)
class Document:
    path: Path
    format: str
    pages: tuple[Page, ...]

    @property
    def text(self) -> str:
        return "\n".join(p.text for p in self.pages)


def read_txt(path: Path) -> Document:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise IngestionError("read", path, f"cannot read file: {exc.strerror or exc}") from exc
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise IngestionError("decode", path, f"not valid UTF-8 (byte offset {exc.start})") from exc
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if not text.strip():
        raise IngestionError("extract", path, "file contains no text")
    return Document(path, "txt", (Page(1, text),))


def read_pdf(path: Path) -> Document:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(str(path))
        pages = tuple(Page(i, page.extract_text() or "") for i, page in enumerate(reader.pages, start=1))
    except OSError as exc:
        raise IngestionError("read", path, f"cannot read file: {exc.strerror or exc}") from exc
    except (PdfReadError, ValueError, KeyError, TypeError) as exc:
        raise IngestionError("parse", path, f"not a readable PDF: {exc}") from exc
    if not pages:
        raise IngestionError("parse", path, "PDF has no pages")
    if not any(p.text.strip() for p in pages):
        raise IngestionError("extract", path, "PDF has no extractable text layer (OCR is out of scope)")
    return Document(path, "pdf", pages)


def load_document(path: str | Path) -> Document:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise IngestionError("format", path, f"unsupported format '{suffix}', expected one of {', '.join(SUPPORTED_SUFFIXES)}")
    if not path.is_file():
        raise IngestionError("read", path, "file does not exist")
    return read_pdf(path) if suffix == ".pdf" else read_txt(path)

