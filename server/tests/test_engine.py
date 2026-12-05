import io

import pytest
from docx import Document

from app.core.config import Settings
from app.engine import text as T
from app.engine.analyze import analyze
from app.engine.extract import InputRejected, check_text, extract

S = Settings(_env_file=None)
LIMITS = {"max_bytes": S.max_file_bytes, "max_words": S.max_words}

AR = (
    "ذهبتُ إلى السوق صباحاً، وكان الجو بارداً. اشتريت الخبز والتمر ثم عدت إلى البيت.\n\n"
    "في الطريق قابلت جاري أبا علي، وتحدثنا طويلاً عن المطر الذي لم ينزل هذا العام، "
    "وعن أسعار الطماطم التي ارتفعت كثيراً في الأسابيع الماضية حتى صار الناس يشترونها بالحبة."
)
EN = (
    "I walked to the market early. It was cold, and the stalls were half empty.\n\n"
    "On the way back I ran into my neighbour, and we talked for far too long about the rain "
    "that never came this year, and about tomato prices, which have doubled since the spring."
)


def test_normalize_counts_and_strips_invisible():
    n = T.normalize("hello​world‮ test x")
    assert n.text == "helloworld testx".replace("testx", "test x")
    assert n.invisible_counts == {"ZERO WIDTH SPACE": 1, "RLO": 1}
    assert n.odd_space_count == 1


def test_word_count_arabic_and_english():
    assert T.count_words("مرحباً بالعالم hello world") == 4
    assert T.count_words("الـــكتاب") == 1


def test_detect_language():
    assert T.detect_language(AR) == "ar"
    assert T.detect_language(EN) == "en"
    assert T.detect_language("هذا النص mixed with English words here") == "mixed"


def test_paragraphs_and_sentences():
    assert len(T.paragraphs(AR)) == 2
    assert len(T.sentences("جملة أولى. جملة ثانية؟ Third one!")) == 3


def test_word_limit_rejected():
    with pytest.raises(InputRejected) as exc:
        check_text("word " * 25001, source="paste", max_words=25000)
    assert exc.value.code == "too_many_words"
    assert check_text("word " * 25000, source="paste", max_words=25000).word_count == 25000


def test_file_limits():
    with pytest.raises(InputRejected) as exc:
        extract(b"x" * 11, "a.txt", max_bytes=10, max_words=100)
    assert exc.value.code == "file_too_large"
    with pytest.raises(InputRejected) as exc:
        extract(b"hello", "a.exe", **LIMITS)
    assert exc.value.code == "unsupported_format"
    with pytest.raises(InputRejected) as exc:
        extract(b"   ", "a.txt", **LIMITS)
    assert exc.value.code == "empty"


def test_extract_txt_utf8_and_cp1256():
    assert "السوق" in extract(AR.encode("utf-8"), "a.txt", **LIMITS).text
    assert "السوق" in extract("ذهبت إلى السوق اليوم".encode("cp1256"), "a.txt", **LIMITS).text


def test_extract_docx():
    doc = Document()
    for p in AR.split("\n\n"):
        doc.add_paragraph(p)
    buf = io.BytesIO()
    doc.save(buf)
    out = extract(buf.getvalue(), "a.docx", **LIMITS)
    assert out.source == "docx" and "السوق" in out.text


def _pdf(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


def test_extract_pdf():
    out = extract(_pdf("Hello from a PDF file"), "a.pdf", **LIMITS)
    assert out.source == "pdf" and "Hello" in out.text


def test_unreadable_pdf():
    with pytest.raises(InputRejected) as exc:
        extract(b"%PDF-garbage", "a.pdf", **LIMITS)
    assert exc.value.code in {"unreadable_pdf", "empty"}


@pytest.mark.parametrize("sample", [AR, EN])
def test_analyze_shape(sample):
    r = analyze(sample, S, use_default_classifier=False)
    assert 0.0 <= r.score <= 1.0
    assert r.label in {"likely_human", "inconclusive", "likely_ai"}
    assert 3 <= len(r.explanation["ar"]) <= 5
    assert len(r.explanation["ar"]) == len(r.explanation["en"])
    assert len(r.paragraphs) == 2
    assert r.weights["classifier"] == 0.0
    assert abs(sum(r.weights.values()) - 1.0) < 1e-6
    assert "classifier_unavailable" in r.notes


def test_explanation_never_claims_proof():
    r = analyze(EN, S, use_default_classifier=False)
    joined = " ".join(r.explanation["en"]).lower()
    assert "proof" not in joined or "not proof" in joined
    assert "definitely" not in joined


def test_inconclusive_is_labeled_and_explained():
    class Fixed:
        name = "fixed"

        def predict(self, texts):
            return [0.5] * len(texts)

    s = S.model_copy(
        update={"weight_classifier": 1.0, "weight_statistics": 0.0, "weight_structure": 0.0}
    )
    r = analyze(EN, s, classifier=Fixed())
    assert r.label == "inconclusive"
    assert "inconclusive" in r.explanation["en"][0]


def test_invisible_characters_signal():
    r = analyze(EN.replace(" ", " ​", 10), S, use_default_classifier=False)
    assert r.signals["invisible_characters"] is True
    assert any("Invisible" in p for p in r.explanation["en"])


def test_large_input_is_fast():
    import time

    big = " ".join([EN] * 400)  # ~25k words
    t0 = time.perf_counter()
    analyze(big, S, use_default_classifier=False)
    assert time.perf_counter() - t0 < 15
