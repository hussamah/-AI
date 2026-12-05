"""Text extraction from uploaded files (PDF, DOCX, TXT) with size and word limits."""

from __future__ import annotations

import io
from dataclasses import dataclass, field

from charset_normalizer import from_bytes

from app.engine.text import count_words


class InputRejected(ValueError):
    """The input breaks a limit or cannot be read. `code` is stable for clients."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


SUPPORTED = {"pdf", "docx", "txt"}


@dataclass
class Extracted:
    text: str
    source: str
    word_count: int
    metadata_signals: dict[str, bool] = field(default_factory=dict)


def _from_txt(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        best = from_bytes(data).best()
        if best is None:
            raise InputRejected("unreadable_text", "Could not detect the text encoding.") from None
        return str(best)


def _from_pdf(data: bytes) -> tuple[str, dict[str, bool]]:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:  # pypdf raises many types on malformed files
        raise InputRejected("unreadable_pdf", "The PDF could not be read.") from exc
    signals = {"c2pa_manifest": b"c2pa" in data or b"jumb" in data}
    return "\n\n".join(p.strip() for p in pages if p.strip()), signals


def _from_docx(data: bytes) -> tuple[str, dict[str, bool]]:
    import zipfile

    from docx import Document

    try:
        doc = Document(io.BytesIO(data))
        names = zipfile.ZipFile(io.BytesIO(data)).namelist()
    except Exception as exc:
        raise InputRejected("unreadable_docx", "The DOCX file could not be read.") from exc
    text = "\n\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())
    signals = {"c2pa_manifest": any("c2pa" in n.lower() for n in names)}
    return text, signals


def extract(data: bytes, filename: str, *, max_bytes: int, max_words: int) -> Extracted:
    if len(data) > max_bytes:
        raise InputRejected("file_too_large", f"File exceeds {max_bytes // (1024 * 1024)} MB.")
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in SUPPORTED:
        raise InputRejected("unsupported_format", "Supported formats: PDF, DOCX, TXT.")
    signals: dict[str, bool] = {}
    if ext == "txt":
        text = _from_txt(data)
    elif ext == "pdf":
        text, signals = _from_pdf(data)
    else:
        text, signals = _from_docx(data)
    return check_text(text, source=ext, max_words=max_words, metadata_signals=signals)


def check_text(
    text: str, *, source: str, max_words: int, metadata_signals: dict[str, bool] | None = None
) -> Extracted:
    n = count_words(text)
    if n == 0:
        raise InputRejected("empty", "No readable text was found.")
    if n > max_words:
        raise InputRejected("too_many_words", f"Text has {n} words; the limit is {max_words}.")
    return Extracted(
        text=text, source=source, word_count=n, metadata_signals=metadata_signals or {}
    )
