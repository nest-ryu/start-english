# -*- coding: utf-8 -*-
"""레슨 1개를 인쇄용 PDF 학습지로 만든다.

인쇄 기준(그동안 만든 학습지와 동일):
 - 흰 바탕, 짙은 배경색 없음, 연한 회색 구분선
 - 한글 폰트는 나눔고딕(Regular/Bold) 내장. 폰트 파일이 없으면 HYSMyeongJo-Medium 사용
 - A4, 좌우 여백 20mm, 아래에 쪽번호
"""

import os
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

import config

INK = colors.HexColor("#1a1a1a")
GRAY = colors.HexColor("#6b7280")
LIGHT = colors.HexColor("#8b949e")
RULE = colors.HexColor("#d7dbe0")

PAGE_W, PAGE_H = A4
MARGIN_X = 20 * mm
MARGIN_TOP = 18 * mm
MARGIN_BOTTOM = 20 * mm
CONTENT_W = PAGE_W - 2 * MARGIN_X

CHECKLIST = [
    "핵심 문장을 소리 내어 3번 읽기",
    "대화를 A·B 역할을 나누어 읽기",
    "핵심 패턴으로 내 문장을 만들어 말해 보기",
]

_fonts = None


def register_fonts():
    """나눔고딕을 등록하고 (본문, 굵게) 폰트 이름을 돌려준다."""
    global _fonts
    if _fonts:
        return _fonts
    regular = os.path.join(config.FONT_DIR, "NanumGothic-Regular.ttf")
    bold = os.path.join(config.FONT_DIR, "NanumGothic-Bold.ttf")
    try:
        pdfmetrics.registerFont(TTFont("NanumGothic", regular))
        pdfmetrics.registerFont(TTFont("NanumGothic-Bold", bold))
        pdfmetrics.registerFontFamily("NanumGothic", normal="NanumGothic",
                                      bold="NanumGothic-Bold", italic="NanumGothic",
                                      boldItalic="NanumGothic-Bold")
        _fonts = ("NanumGothic", "NanumGothic-Bold")
    except Exception:  # 폰트 파일이 없거나 읽을 수 없을 때
        pdfmetrics.registerFont(UnicodeCIDFont("HYSMyeongJo-Medium"))
        _fonts = ("HYSMyeongJo-Medium", "HYSMyeongJo-Medium")
    return _fonts


def _styles():
    body, bold = register_fonts()
    s = {}
    s["eyebrow"] = ParagraphStyle("eyebrow", fontName=body, fontSize=8.5, leading=11, textColor=LIGHT)
    s["date"] = ParagraphStyle("date", fontName=body, fontSize=9.5, leading=13, textColor=GRAY)
    s["title"] = ParagraphStyle("title", fontName=bold, fontSize=19, leading=26, textColor=INK,
                                spaceBefore=1, spaceAfter=2)
    s["label"] = ParagraphStyle("label", fontName=body, fontSize=7.5, leading=10, textColor=LIGHT)
    s["key_en"] = ParagraphStyle("key_en", fontName=bold, fontSize=13.5, leading=19, textColor=INK,
                                 spaceBefore=1)
    s["key_ko"] = ParagraphStyle("key_ko", fontName=body, fontSize=9.5, leading=14, textColor=GRAY)
    s["h2"] = ParagraphStyle("h2", fontName=bold, fontSize=10.5, leading=14, textColor=INK)
    s["speaker"] = ParagraphStyle("speaker", fontName=bold, fontSize=10.5, leading=16, textColor=INK)
    s["en"] = ParagraphStyle("en", fontName=body, fontSize=10.5, leading=16, textColor=INK)
    s["ko"] = ParagraphStyle("ko", fontName=body, fontSize=9, leading=14, textColor=GRAY)
    s["practice_en"] = ParagraphStyle("practice_en", fontName=bold, fontSize=10.5, leading=15, textColor=INK)
    s["pattern"] = ParagraphStyle("pattern", fontName=bold, fontSize=10, leading=15, textColor=INK)
    s["sim_en"] = ParagraphStyle("sim_en", fontName=body, fontSize=10, leading=15, textColor=INK)
    s["sim_ko"] = ParagraphStyle("sim_ko", fontName=body, fontSize=9, leading=13, textColor=GRAY)
    s["note"] = ParagraphStyle("note", fontName=body, fontSize=9, leading=15, textColor=INK)
    s["check"] = ParagraphStyle("check", fontName=body, fontSize=9.5, leading=16, textColor=INK)
    return s


def _rule(width=CONTENT_W, thickness=0.6, color=RULE):
    t = Table([[""]], colWidths=[width], rowHeights=[0.1])
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), thickness, color),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t


def _heading(text, styles):
    t = Table([[Paragraph(escape(text), styles["h2"])]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 0.6, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def _box(flowables, pad=9):
    t = Table([[flowables]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), pad),
        ("RIGHTPADDING", (0, 0), (-1, -1), pad),
        ("TOPPADDING", (0, 0), (-1, -1), pad - 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad - 1),
    ]))
    return t


def _practice_table(lesson, styles):
    """3번 항목: 핵심 문장 · 핵심 패턴 · 비슷한 활용 표현."""
    key_cell = [Paragraph(escape(lesson.get("key_en", "")), styles["practice_en"]),
                Paragraph(escape(lesson.get("key_ko", "")), styles["ko"])]

    sim_cell = []
    for item in lesson.get("similar_expressions") or []:
        sim_cell.append(Paragraph("·&nbsp;&nbsp;" + escape(item.get("en", "")), styles["sim_en"]))
        sim_cell.append(Paragraph(escape(item.get("ko", "")), styles["sim_ko"]))
        sim_cell.append(Spacer(1, 5))
    if sim_cell:
        sim_cell.pop()

    rows = [
        [Paragraph("핵심 문장", styles["label"]), key_cell],
        [Paragraph("핵심 패턴", styles["label"]),
         Paragraph(escape(lesson.get("key_pattern", "")), styles["pattern"])],
        [Paragraph("비슷한 활용 표현", styles["label"]), sim_cell],
    ]
    t = Table(rows, colWidths=[26 * mm, CONTENT_W - 26 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, RULE),
    ]))
    return t


def _dialogue_table(dialogue, styles):
    rows = []
    for line in dialogue:
        cell = [Paragraph(escape(line.get("en", "")), styles["en"]),
                Paragraph(escape(line.get("ko", "")), styles["ko"])]
        rows.append([Paragraph(escape(line.get("speaker", "")), styles["speaker"]), cell])
    t = Table(rows, colWidths=[9 * mm, CONTENT_W - 9 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def _footer(month_label):
    body, _ = register_fonts()

    def draw(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.6)
        canvas.line(MARGIN_X, 14 * mm, PAGE_W - MARGIN_X, 14 * mm)
        canvas.setFont(body, 7.5)
        canvas.setFillColor(LIGHT)
        canvas.drawString(MARGIN_X, 10 * mm, f"스타트 잉글리쉬 · {month_label}")
        canvas.drawRightString(PAGE_W - MARGIN_X, 10 * mm, f"{doc.page}")
        canvas.restoreState()

    return draw


def build_lesson_pdf(lesson, month_label):
    """레슨 하나를 PDF bytes 로 만든다."""
    styles = _styles()
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=MARGIN_X, rightMargin=MARGIN_X,
        topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOTTOM,
        title=f"{lesson.get('date', '')} {lesson.get('title', '')}".strip(),
        author="스타트 잉글리쉬 학습지",
    )

    story = []
    story.append(Paragraph(escape(f"스타트 잉글리쉬 · {month_label} 학습지"), styles["eyebrow"]))
    story.append(Spacer(1, 3))
    story.append(_rule())
    story.append(Spacer(1, 8))
    story.append(Paragraph(escape(f"{lesson.get('date', '')} ({lesson.get('weekday', '')})"), styles["date"]))
    story.append(Paragraph(escape(lesson.get("title", "")), styles["title"]))
    story.append(Spacer(1, 8))

    key_cell = [
        Paragraph("TODAY'S KEY SENTENCE", styles["label"]),
        Paragraph(escape(lesson.get("key_en", "")), styles["key_en"]),
        Paragraph(escape(lesson.get("key_ko", "")), styles["key_ko"]),
    ]
    story.append(_box(key_cell))
    story.append(Spacer(1, 14))

    story.append(_heading("전체 대화", styles))
    story.append(Spacer(1, 6))
    story.append(_dialogue_table(lesson.get("dialogue", []), styles))
    story.append(Spacer(1, 4))

    if lesson.get("key_pattern"):
        story.append(KeepTogether([
            _heading("핵심 표현 & 비슷한 활용 표현", styles),
            Spacer(1, 7),
            _practice_table(lesson, styles),
        ]))
        story.append(Spacer(1, 14))

    if lesson.get("note"):
        story.append(KeepTogether([
            _heading("학습 포인트", styles),
            Spacer(1, 5),
            _box([Paragraph(escape(lesson["note"]), styles["note"])], pad=8),
        ]))
        story.append(Spacer(1, 10))

    check_items = [Paragraph("오늘의 학습 체크", styles["label"]), Spacer(1, 2)]
    check_items += [Paragraph(f"□&nbsp;&nbsp;{escape(item)}", styles["check"]) for item in CHECKLIST]
    story.append(KeepTogether([_box(check_items, pad=8)]))

    doc.build(story, onFirstPage=_footer(month_label), onLaterPages=_footer(month_label))
    buf.seek(0)
    return buf.getvalue()
