#!/usr/bin/env python3
"""
Сборка отчёта о прохождении учебной практики (ПМ.04) строго по структуре
приложения 1 методических указаний (18 слайдов-шаблонов + расширенная
практическая часть). PowerPoint 2007+ (.pptx), формат A4 landscape.

Брендинг «Синергия»: красный акцент, серая полоса на титуле, логотип
воссоздан фигурами, красный носорог — изображение из шаблона.
"""

import os
from PIL import Image
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

# ------------------------------------------------------------------ константы
import os as _os
BASE = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # корень репозитория
FIG = f"{BASE}/assets/figures"
SHOT = f"{BASE}/assets/screenshots"
RES = f"{BASE}/src/2.1_python_analysis/results"
SIGN = f"{BASE}/assets/signature.png"
RHINO = f"{BASE}/assets/tpl_imgs/p1_0_x27.png"
OUT = f"{BASE}/02_report/отчёт_ПМ04_Арташина.pptx"

W, H = Pt(841.92), Pt(595.44)          # A4 landscape, как в шаблоне
ML = Pt(36)                             # левое/правое поле

NAVY = RGBColor(0x1F, 0x4E, 0x79)
BLUE = RGBColor(0x2E, 0x75, 0xB6)
RED = RGBColor(0xC0, 0x00, 0x00)
GRAY = RGBColor(0x5A, 0x6B, 0x7C)
LGRAY = RGBColor(0x8A, 0x97, 0xA5)
BAND = RGBColor(0x7F, 0x8C, 0xA8)       # серая полоса титула
LIGHT = RGBColor(0xE8, 0xF0, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x22, 0x30, 0x3F)
FONT = "Arial"

STAGE_ORG = "Организационный этап"
STAGE_MAIN = "Основной этап"
STAGE_END = "Заключительный этап"

prs = Presentation()
prs.slide_width = Emu(int(W))
prs.slide_height = Emu(int(H))
BLANK = prs.slide_layouts[6]

_page = {"n": 0}


# ------------------------------------------------------------------ утилиты
def txbox(slide, x, y, w, h):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return tf


def set_run(r, text, size, color=DARK, bold=False, italic=False, font=FONT):
    r.text = text
    r.font.size = Pt(size)
    r.font.color.rgb = color
    r.font.bold = bold
    r.font.italic = italic
    r.font.name = font
    # кириллица в том же шрифте
    rPr = r._r.get_or_add_rPr()
    for tag in ("a:latin", "a:cs", "a:ea"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", font)


def para(tf, text, size, color=DARK, bold=False, italic=False,
         align=PP_ALIGN.LEFT, space_after=4, space_before=0, first=False,
         line=1.15):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_after = Pt(space_after)
    p.space_before = Pt(space_before)
    p.line_spacing = line
    if text:
        set_run(p.add_run(), text, size, color, bold, italic)
    return p


def rect(slide, x, y, w, h, fill=None, line=None, line_w=1.0):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_w)
    sh.shadow.inherit = False
    return sh


def pic_fit(slide, path, x, y, w, h):
    """Вписывает картинку в прямоугольник (x,y,w,h) с сохранением пропорций,
    центрируя по горизонтали и вертикали. Возвращает (left, top, w, h)."""
    iw, ih = Image.open(path).size
    box_ar = w / h
    img_ar = iw / ih
    if img_ar >= box_ar:
        nw, nh = w, int(w / img_ar)
    else:
        nh, nw = h, int(h * img_ar)
    nx = x + int((w - nw) / 2)
    ny = y + int((h - nh) / 2)
    slide.shapes.add_picture(path, nx, ny, nw, nh)
    return nx, ny, nw, nh


def logo(slide, x, y, h=Pt(30)):
    """Логотип «Синергия»: красный квадрат с белым шевроном + двухстрочный
    синий логотип-текст."""
    sq = rect(slide, x, y, h, h, fill=RED)
    tf = sq.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    set_run(p.add_run(), "«", int(h.pt * 0.62), WHITE, bold=True)

    tx = x + h + Pt(7)
    tw = Pt(150)
    tf2 = txbox(slide, tx, y - Pt(2), tw, h + Pt(4))
    para(tf2, "УНИВЕРСИТЕТ", int(h.pt * 0.40), NAVY, bold=True,
         space_after=0, first=True, line=1.0)
    para(tf2, "СИНЕРГИЯ", int(h.pt * 0.56), NAVY, bold=True,
         space_after=0, line=1.0)


def header(slide, stage=None):
    """Верх колонки: логотип слева, этап — справа."""
    logo(slide, ML, Pt(16), Pt(26))
    if stage:
        tf = txbox(slide, W - ML - Pt(260), Pt(20), Pt(260), Pt(18))
        para(tf, stage, 10.5, LGRAY, italic=True, align=PP_ALIGN.RIGHT,
             first=True, space_after=0)


def footer(slide):
    _page["n"] += 1
    n = _page["n"]
    rect(slide, ML, Pt(556), W - 2 * ML, Pt(0.8), fill=RGBColor(0xD8, 0xDE, 0xE8))
    tf = txbox(slide, ML, Pt(562), Pt(255), Pt(14))
    para(tf, "Учебная практика · ПМ.04 Основы программирования", 8.5, LGRAY,
         first=True, space_after=0)
    tf2 = txbox(slide, W / 2 - Pt(120), Pt(562), Pt(240), Pt(14))
    para(tf2, "МФПУ «Синергия» · 09.02.07 · 2025", 8.5, LGRAY,
         align=PP_ALIGN.CENTER, first=True, space_after=0)
    tf3 = txbox(slide, W - ML - Pt(60), Pt(562), Pt(60), Pt(14))
    para(tf3, str(n), 8.5, LGRAY, align=PP_ALIGN.RIGHT, first=True, space_after=0)


def slide_title(slide, title, subtitle=None):
    """Заголовок контентного слайда + красная линейка.

    Кегль подбирается автоматически, чтобы заголовок не переносился
    на вторую строку (перенос наваливался на красную линейку/контент).
    """
    size = 23
    box_w_pt = (W - 2 * ML) / 12700          # ширина строки в пунктах
    while size > 15 and len(title) * 0.64 * size > box_w_pt:
        size -= 1
    tf = txbox(slide, ML, Pt(56), W - 2 * ML, Pt(30))
    para(tf, title, size, NAVY, bold=True, first=True, space_after=0, line=1.0)
    rect(slide, ML, Pt(90), Pt(54), Pt(3), fill=RED)
    if subtitle:
        tf2 = txbox(slide, ML, Pt(98), W - 2 * ML, Pt(18))
        para(tf2, subtitle, 12.5, GRAY, first=True, space_after=0)


def new_slide(stage=None, title=None, subtitle=None):
    s = prs.slides.add_slide(BLANK)
    header(s, stage)
    if title:
        slide_title(s, title, subtitle)
    return s


def bullets(slide, x, y, w, h, items, size=12.5, color=DARK, marker="•  ",
            gap=5, line=1.18):
    """Маркированный список. items — строки; строка, начинающаяся с '  ',
    продолжает предыдущий пункт (отступ)."""
    tf = txbox(slide, x, y, w, h)
    first = True
    for it in items:
        cont = it.startswith("  ")
        text = it if not cont else it
        p = para(tf, "", size, color, first=first, space_after=gap, line=line)
        first = False
        p.level = 1 if cont else 0
        if not cont:
            set_run(p.add_run(), marker, size, RED if marker == "•  " else color,
                    bold=False)
        else:
            set_run(p.add_run(), "      ", size, color)
        set_run(p.add_run(), text.strip(), size, color)
    return tf


def caption(slide, text, x, y, w):
    tf = txbox(slide, x, y, w, Pt(16))
    para(tf, text, 10.5, GRAY, italic=True, align=PP_ALIGN.CENTER,
         first=True, space_after=0)


def note_box(slide, x, y, w, h, title, lines, tcolor=NAVY, fill=LIGHT):
    """Информационный бокс с заголовком."""
    rect(slide, x, y, w, h, fill=fill, line=RGBColor(0xBC, 0xD7, 0xF2))
    tf = txbox(slide, x + Pt(10), y + Pt(7), w - Pt(20), h - Pt(14))
    para(tf, title, 11.5, tcolor, bold=True, first=True, space_after=3)
    for ln in lines:
        para(tf, ln, 10.5, DARK, space_after=2, line=1.12)


def style_table(tbl, header_fill=NAVY, size=10.5, header_size=10.5):
    """Штатная сетка + ручная заливка шапки."""
    # убираем «синюю» тему по умолчанию -> обычная сетка
    tblPr = tbl._tbl.tblPr
    for el in tblPr.findall(qn("a:tableStyleId")):
        tblPr.remove(el)
    sid = tblPr.makeelement(qn("a:tableStyleId"), {})
    sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # No Style, Table Grid
    tblPr.append(sid)


def cell_text(cell, text, size=10.5, color=DARK, bold=False,
              align=PP_ALIGN.LEFT, fill=None):
    if fill is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
    else:
        cell.fill.background()
    cell.margin_left = Pt(5)
    cell.margin_right = Pt(5)
    cell.margin_top = Pt(3)
    cell.margin_bottom = Pt(3)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = 1.05
    set_run(p.add_run(), text, size, color, bold)


def signature_block(slide, x, y, w=Pt(170)):
    """Подпись студента: картинка подписи + расшифровка (только поля
    обучающегося)."""
    tf = txbox(slide, x, y, w, Pt(14))
    para(tf, "Обучающийся:", 10.5, GRAY, first=True, space_after=0)
    # подпись
    iw, ih = Image.open(SIGN).size
    sw = Pt(120)
    sh_ = int(sw * ih / iw)
    slide.shapes.add_picture(SIGN, x + Pt(6), y + Pt(16), sw, sh_)
    # линия и расшифровка
    ly = y + Pt(16) + sh_ + Pt(2)
    rect(slide, x, ly, w, Pt(0.8), fill=GRAY)
    tf2 = txbox(slide, x, ly + Pt(3), w, Pt(30))
    para(tf2, "Арташина А. А.", 11, DARK, bold=True, first=True, space_after=0)
    para(tf2, "06.07.2025", 9.5, GRAY, space_after=0)


def page_count():
    return len(prs.slides.__iter__.__self__._sldIdLst)


def save():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    prs.save(OUT)
    print(f"сохранено: {OUT}  (слайдов: {len(prs.slides._sldIdLst)})")
