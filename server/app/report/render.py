"""PDF and DOCX reports with correct Arabic shaping and right-to-left layout.

PDF: fpdf2 with the HarfBuzz shaping engine and bundled Noto Sans Arabic / Inter.
DOCX: paragraphs marked bidi/RTL; Word shapes Arabic itself.
Paragraph colors are always paired with a text label so color is never the only cue.
"""

from __future__ import annotations

import io
from pathlib import Path

FONTS = Path(__file__).parent / "fonts"

LABELS = {
    "ar": {
        "likely_human": "■ يُرجَّح بشري",
        "inconclusive": "▲ مختلط / غير حاسم",
        "likely_ai": "● يُرجَّح مولَّد",
    },
    "en": {
        "likely_human": "■ Likely human",
        "inconclusive": "▲ Mixed / inconclusive",
        "likely_ai": "● Likely AI",
    },
}
OVERALL = {
    "ar": {"likely_human": "احتمال منخفض", "inconclusive": "غير حاسم", "likely_ai": "احتمال مرتفع"},
    "en": {
        "likely_human": "Low likelihood",
        "inconclusive": "Inconclusive",
        "likely_ai": "High likelihood",
    },
}
COLORS = {
    "likely_human": (215, 242, 220),
    "inconclusive": (255, 233, 184),
    "likely_ai": (249, 210, 208),
}
T = {
    "ar": {
        "title": "تقرير كشّاف النصوص",
        "score": "احتمال أن يكون النص مولَّداً بالذكاء الاصطناعي",
        "why": "التفسير",
        "paras": "الفقرات",
        "engines": "مساهمة المحركات",
        "classifier": "المصنّف",
        "statistics": "الإحصاء",
        "structure": "البنية",
        "na": "غير متاح",
        "disclaimer": "هذه النتيجة تقدير احتمالي وليست دليلاً على أن النص مكتوب بالذكاء الاصطناعي.",
        "text_gone": "حُذف النص الأصلي بعد 15 يوماً، فيعرض التقرير الدرجات فقط.",
    },
    "en": {
        "title": "Detector report",
        "score": "Probability that the text is AI-generated",
        "why": "Explanation",
        "paras": "Paragraphs",
        "engines": "Engine contributions",
        "classifier": "Classifier",
        "statistics": "Statistics",
        "structure": "Structure",
        "na": "n/a",
        "disclaimer": "This result is a probabilistic estimate, not proof that the text was AI-generated.",
        "text_gone": "The original text was deleted after 15 days; the report shows scores only.",
    },
}


def _para_head(p: dict, lang: str) -> str:
    word = "الفقرة" if lang == "ar" else "Paragraph"
    return f"{word} {p['index'] + 1}: {LABELS[lang][p['label']]} · {round(p['score'] * 100)}%"


def _paragraph_texts(text: str | None, n: int) -> list[str | None]:
    if text is None:
        return [None] * n
    from app.engine.text import normalize, paragraphs

    paras = paragraphs(normalize(text).text) or [text]
    return (paras + [None] * n)[:n]


def pdf(result: dict, text: str | None, lang: str = "ar") -> bytes:
    from fpdf import FPDF

    rtl = lang == "ar"
    t = T[lang]
    doc = FPDF(format="A4")
    doc.set_margins(18, 18, 18)
    doc.add_font("NotoArabic", fname=str(FONTS / "NotoSansArabic-Variable.ttf"))
    doc.add_font("Inter", fname=str(FONTS / "Inter-Variable.ttf"))
    doc.set_fallback_fonts(["Inter"] if rtl else ["NotoArabic"])
    doc.set_font("NotoArabic" if rtl else "Inter", size=11)
    doc.set_text_shaping(use_shaping_engine=True, direction="rtl" if rtl else "ltr")
    align = "R" if rtl else "L"
    doc.add_page()
    w = doc.epw

    doc.set_font(size=18)
    doc.multi_cell(w, 10, t["title"], align=align, new_x="LMARGIN", new_y="NEXT")
    doc.set_font(size=11)
    doc.multi_cell(w, 7, t["score"], align=align, new_x="LMARGIN", new_y="NEXT")
    doc.set_font(size=28)
    pct = round(result["score"] * 100)
    doc.multi_cell(
        w,
        14,
        f"{pct}% · {OVERALL[lang][result['label']]}",
        align=align,
        new_x="LMARGIN",
        new_y="NEXT",
    )

    doc.set_font(size=13)
    doc.ln(2)
    doc.multi_cell(w, 8, t["engines"], align=align, new_x="LMARGIN", new_y="NEXT")
    doc.set_font(size=10)
    for key in ("classifier", "statistics", "structure"):
        v = result["engines"].get(key)
        wt = result["weights"].get(key, 0)
        val = t["na"] if v is None else f"{round(v * 100)}%"
        doc.multi_cell(
            w, 6, f"{t[key]}: {val} (×{wt:.2f})", align=align, new_x="LMARGIN", new_y="NEXT"
        )

    doc.set_font(size=13)
    doc.ln(2)
    doc.multi_cell(w, 8, t["why"], align=align, new_x="LMARGIN", new_y="NEXT")
    doc.set_font(size=10)
    for point in result["explanation"][lang]:
        doc.multi_cell(w, 6, f"• {point}", align=align, new_x="LMARGIN", new_y="NEXT")

    doc.set_font(size=13)
    doc.ln(2)
    doc.multi_cell(w, 8, t["paras"], align=align, new_x="LMARGIN", new_y="NEXT")
    doc.set_font(size=10)
    texts = _paragraph_texts(text, len(result["paragraphs"]))
    if text is None:
        doc.multi_cell(w, 6, t["text_gone"], align=align, new_x="LMARGIN", new_y="NEXT")
    for p, ptext in zip(result["paragraphs"], texts, strict=True):
        doc.set_fill_color(*COLORS[p["label"]])
        head = _para_head(p, lang)
        body = head if ptext is None else f"{head}\n{ptext}"
        doc.multi_cell(w, 6, body, align=align, fill=True, new_x="LMARGIN", new_y="NEXT")
        doc.ln(1.5)

    doc.ln(3)
    doc.set_font(size=9)
    doc.multi_cell(w, 5, t["disclaimer"], align=align, new_x="LMARGIN", new_y="NEXT")
    return bytes(doc.output())


def docx(result: dict, text: str | None, lang: str = "ar") -> bytes:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    rtl = lang == "ar"
    t = T[lang]
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Noto Sans Arabic" if rtl else "Inter"
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    fonts.set(qn("w:cs"), "Noto Sans Arabic")

    def para(
        txt: str, size: int = 11, bold: bool = False, shade: tuple[int, int, int] | None = None
    ):
        p = doc.add_paragraph()
        if rtl:
            ppr = p._p.get_or_add_pPr()
            bidi = OxmlElement("w:bidi")
            ppr.insert(0, bidi)
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = p.add_run(txt)
        run.font.size = Pt(size)
        run.bold = bold
        if rtl:
            run._r.get_or_add_rPr().append(OxmlElement("w:rtl"))
            run.font.complex_script = True
            run._r.get_or_add_rPr().append(_cs_size(size))
        if shade:
            ppr = p._p.get_or_add_pPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:fill"), "{:02X}{:02X}{:02X}".format(*shade))
            ppr.append(shd)
        return run

    def _cs_size(size: int):
        el = OxmlElement("w:szCs")
        el.set(qn("w:val"), str(size * 2))
        return el

    para(t["title"], 18, True)
    para(t["score"], 11)
    para(
        f"{round(result['score'] * 100)}% · {OVERALL[lang][result['label']]}", 24, True
    ).font.color.rgb = RGBColor(0x0F, 0x4C, 0x5C)
    para(t["engines"], 13, True)
    for key in ("classifier", "statistics", "structure"):
        v = result["engines"].get(key)
        val = t["na"] if v is None else f"{round(v * 100)}%"
        para(f"{t[key]}: {val} (×{result['weights'].get(key, 0):.2f})", 10)
    para(t["why"], 13, True)
    for point in result["explanation"][lang]:
        para(f"• {point}", 10)
    para(t["paras"], 13, True)
    if text is None:
        para(t["text_gone"], 10)
    texts = _paragraph_texts(text, len(result["paragraphs"]))
    for p, ptext in zip(result["paragraphs"], texts, strict=True):
        para(
            f"{p['index'] + 1}. {LABELS[lang][p['label']]} · {round(p['score'] * 100)}%",
            10,
            True,
            COLORS[p["label"]],
        )
        if ptext:
            para(ptext, 10, False, COLORS[p["label"]])
    para(t["disclaimer"], 9)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
