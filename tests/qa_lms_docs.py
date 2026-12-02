#!/usr/bin/env python3
"""
Сплошная проверка документов для LMS (без визуального просмотра):
  1) PPTX отчёта: границы слайда, наложения текстовых рамок, шрифты.
  2) PDF отчёта и комплекта: поля, наложения на уровне СТРОК
     (текст/текст, текст/картинка), картинки — взаимно и в границах,
     встроенные шрифты, единый формат, колонтитулы, выравнивание
     подписей «Рисунок N» под центрами фигур.
  3) Индивидуальное задание: положение заливок, дат, подписи,
     отсутствие шаблонной сноски, нетронутый блок декана.
Запуск: python3 tests/qa_lms_docs.py
"""
import itertools
import os
import sys

import fitz
from pptx import Presentation
from pptx.util import Emu, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT_PPTX = os.path.join(ROOT, "02_report", "отчёт_ПМ04_Арташина.pptx")
REPORT_PDF = os.path.join(ROOT, "02_report", "отчёт_ПМ04_Арташина.pdf")
ASSIGN_PDF = os.path.join(ROOT, "01_individual_assignment",
                          "Индивидуальное_задание_Арташина.pdf")
KIT_PDF = os.path.join(ROOT, "Комплект_ПМ04_Арташина.pdf")

PASS, FAIL = 0, 0


def ok(msg):
    global PASS
    PASS += 1
    print(f"  OK   {msg}")


def bad(msg):
    global FAIL
    FAIL += 1
    print(f"  FAIL {msg}")


def check(cond, msg):
    ok(msg) if cond else bad(msg)


def inter_area(a, b):
    ix0, iy0 = max(a[0], b[0]), max(a[1], b[1])
    ix1, iy1 = min(a[2], b[2]), min(a[3], b[3])
    if ix1 > ix0 and iy1 > iy0:
        return (ix1 - ix0) * (iy1 - iy0), (ix0, iy0, ix1, iy1)
    return 0.0, None


def contains(outer, inner, tol=2.0):
    return (inner[0] >= outer[0] - tol and inner[1] >= outer[1] - tol
            and inner[2] <= outer[2] + tol and inner[3] <= outer[3] + tol)


# ---------------------------------------------------------------- 1. PPTX
def qa_pptx():
    print("\n=== PPTX отчёта ===")
    prs = Presentation(REPORT_PPTX)
    W, H = prs.slide_width, prs.slide_height
    check(W == 10692384 and H == 7562088,
          f"формат A4 landscape ({W}x{H} EMU)")
    check(len(prs.slides._sldIdLst) == 28, "слайдов: 28")

    TOL = Emu(int(0.05 * 914400))
    oob, box_ovl = [], []
    font_names = set()
    for i, slide in enumerate(prs.slides, 1):
        boxes = []
        for sh in slide.shapes:
            if sh.left is None:
                continue
            l, t, r, b = sh.left, sh.top, sh.left + sh.width, sh.top + sh.height
            if l < -TOL or t < -TOL or r > W + TOL or b > H + TOL:
                oob.append((i, sh.name))
            if sh.has_text_frame and sh.text_frame.text.strip():
                boxes.append((l, t, r, b, sh.text_frame.text.strip()[:30]))
                for p in sh.text_frame.paragraphs:
                    for run in p.runs:
                        if run.font.name:
                            font_names.add(run.font.name)
        for a, bb in itertools.combinations(boxes, 2):
            area, _ = inter_area(a, bb)
            if area * (12700 ** -2) > 4:      # > 4 кв.пт
                box_ovl.append((i, a[4], bb[4], round(area / 12700 ** 2)))
    check(not oob, "все фигуры внутри границ слайда"
          + ("" if not oob else f" (нарушений: {len(oob)})"))
    for row in oob[:5]:
        print(f"       {row}")
    check(not box_ovl, "текстовые рамки не пересекаются"
          + ("" if not box_ovl else f" (нарушений: {len(box_ovl)})"))
    for row in box_ovl[:5]:
        print(f"       {row}")
    check(font_names <= {"Arial", "Arial Black", "Times New Roman"},
          f"шрифты прогонов: {sorted(font_names)}")
    pic_oob = []
    for i, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if sh.shape_type == 13 and sh.left is not None:
                if (sh.left < -TOL or sh.top < -TOL
                        or sh.left + sh.width > W + TOL
                        or sh.top + sh.height > H + TOL):
                    pic_oob.append((i, sh.name))
    check(not pic_oob, "картинки в границах слайда")

    # левое поле: боксы заголовков (T=56) и колонтитулов (T=562) от ML=36пт
    ML_PT = Pt(36)
    bad_left = []
    n_titles = n_footers = 0
    for i, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if sh.left is None or not sh.has_text_frame:
                continue
            if abs(sh.top - Pt(56)) <= Pt(2):
                n_titles += 1
                if abs(sh.left - ML_PT) > Pt(1):
                    bad_left.append((i, "заголовок", round(sh.left / 12700, 1)))
            if (abs(sh.top - Pt(562)) <= Pt(2)
                    and sh.text_frame.text.startswith("Учебная")):
                n_footers += 1
                if abs(sh.left - ML_PT) > Pt(1):
                    bad_left.append((i, "колонтитул", round(sh.left / 12700, 1)))
    check(not bad_left,
          f"левое поле 36пт: {n_titles} заголовков, {n_footers} колонтитулов"
          + ("" if not bad_left else f" (отклонения: {bad_left[:5]})"))


# ---------------------------------------------------------------- 2. PDF
def qa_pdf(path, label, expect_pages, slide_mode=False):
    print(f"\n=== {label}: {os.path.basename(path)} ===")
    doc = fitz.open(path)
    check(doc.page_count == expect_pages,
          f"страниц: {doc.page_count} (ожидалось {expect_pages})")

    M = 6.0
    BLEED = 6.0   # допуск на «теневой» выпуск декоративных плашек
    margin_viol, tt_ovl, ti_ovl, ii_ovl, img_oob = [], [], [], [], []
    sizes, footer_y = set(), set()
    captions = {}      # page -> [(caption_line, center_x)]
    figures = {}       # page -> [(bbox, center_x)]

    for pno, page in enumerate(doc, 1):
        W, H = page.rect.width, page.rect.height
        sizes.add((round(W, 1), round(H, 1)))

        # --- строки текста (глифы), а не блоки ---
        lines = []
        for blk in page.get_text("dict")["blocks"]:
            for ln in blk.get("lines", []):
                txt = "".join(sp["text"] for sp in ln["spans"]).strip()
                if txt:
                    lines.append((ln["bbox"], txt))
        imgs = [im["bbox"] for im in page.get_image_info()]
        if not lines and not imgs:
            bad(f"стр.{pno}: пустая страница")

        for bb, txt in lines:
            if bb[0] < M or bb[1] < M or bb[2] > W - M or bb[3] > H - M:
                margin_viol.append((pno, tuple(round(v, 1) for v in bb),
                                    txt[:40]))
            if slide_mode and bb[1] > H - 45:  # колонтитул
                footer_y.add(round(bb[1]))
            if txt.startswith("Рисунок"):
                captions.setdefault(pno, []).append(
                    (txt, (bb[0] + bb[2]) / 2, bb[1]))

        # --- текст × текст ---
        for (a, ta), (b, tb) in itertools.combinations(lines, 2):
            area, _ = inter_area(a, b)
            if area > 20 and (min(a[2] - a[0], b[2] - b[0]) > 1
                              and min(a[3] - a[1], b[3] - b[1]) > 1):
                tt_ovl.append((pno, ta[:30], tb[:30]))

        # --- текст × картинка ---
        for bb, txt in lines:
            for im in imgs:
                w, h = im[2] - im[0], im[3] - im[1]
                if w > 700:                    # фоновая полоса
                    continue
                if contains(im, bb):           # текст целиком на картинке
                    continue                   # (карточка, логотип с «»)
                area, box = inter_area(bb, im)
                if area <= 20:
                    continue
                if h < 12 and box and (box[3] - box[1]) < 4:
                    continue                   # текст стоит на тонкой линии
                ti_ovl.append((pno, txt[:40], tuple(round(v, 1) for v in im)))

        # --- картинка × картинка (допускается полное содержание) ---
        for a, b in itertools.combinations(imgs, 2):
            area, _ = inter_area(a, b)
            if area <= 0:
                continue
            if contains(a, b) or contains(b, a):
                continue                       # тень/вложенная плашка
            ii_ovl.append((pno, tuple(round(v) for v in a),
                           tuple(round(v) for v in b)))

        # --- картинки в границах (допуск на тень) ---
        for im in imgs:
            if (im[0] < -BLEED or im[1] < -BLEED
                    or im[2] > W + BLEED or im[3] > H + BLEED):
                img_oob.append((pno, tuple(round(v, 1) for v in im)))


        # --- подписи к фигурам: центр подписи ≈ центру фигуры сверху ---
        if pno in captions:
            # «фигура»: узкая картинка ИЛИ высокая (исключает тонкие
            # и широкие плашки-фоны вроде полосы с уравнением)
            page_figs = []
            for im in page.get_image_info():
                bb = im["bbox"]
                w, h = bb[2] - bb[0], bb[3] - bb[1]
                if w > 150 and (w < 700 or h > 150):
                    page_figs.append(bb)
            for txt, cx, cap_top in captions[pno]:
                # фигуры над подписью, горизонтально перекрывающие её;
                # если их несколько — сравниваем с центром всей группы
                cands = [f for f in page_figs
                         if f[3] <= cap_top + 12
                         and min(f[2], cx + 220) - max(f[0], cx - 220) > 0]
                if not cands:
                    continue
                gx0 = min(f[0] for f in cands)
                gx1 = max(f[2] for f in cands)
                fcx = (gx0 + gx1) / 2
                if abs(fcx - cx) > 15:
                    bad(f"стр.{pno}: подпись {txt[:30]!r} смещена "
                        f"относительно фигур (Δ={abs(fcx - cx):.0f}пт)")
                else:
                    ok(f"стр.{pno}: подпись «{txt[:28]}…» по центру "
                       f"({'группы из ' + str(len(cands)) if len(cands) > 1 else 'фигуры'} "
                       f"Δ={abs(fcx - cx):.1f}пт)")

    check(not margin_viol, "текст в полях страницы"
          + ("" if not margin_viol else f" (нарушений: {len(margin_viol)})"))
    for row in margin_viol[:6]:
        print(f"       {row}")
    check(not tt_ovl, "наложений текста нет (уровень строк)"
          + ("" if not tt_ovl else f" (нарушений: {len(tt_ovl)})"))
    for row in tt_ovl[:6]:
        print(f"       {row}")
    check(not ti_ovl, "текст не перекрыт картинками"
          + ("" if not ti_ovl else f" (нарушений: {len(ti_ovl)})"))
    for row in ti_ovl[:8]:
        print(f"       {row}")
    check(not ii_ovl, "картинки не перекрываются (кроме вложений)")
    for row in ii_ovl[:5]:
        print(f"       {row}")
    check(not img_oob, "картинки в границах страницы (допуск тени 6пт)")
    for row in img_oob[:5]:
        print(f"       {row}")
    check(len(sizes) == 1, f"единый формат страниц: {sorted(sizes)}")

    # шрифты встроены, нет битых глифов
    fonts, not_embedded, tofu = set(), set(), set()
    for pno, page in enumerate(doc, 1):
        for f in page.get_fonts():
            xref, basefont = f[0], f[3]
            fonts.add(basefont)
            try:
                *_, buf = doc.extract_font(xref)
                if not buf:
                    not_embedded.add(basefont)
            except Exception:
                not_embedded.add(basefont)
        txt = page.get_text()
        if "□" in txt or "\ufffd" in txt:
            tofu.add(pno)
    check(not not_embedded, f"шрифты встроены ({len(fonts)} гарнитур)"
          + ("" if not not_embedded else f", не встроены: {not_embedded}"))
    check(not tofu, "нет битых глифов (□/�)"
          + ("" if not tofu else f" на страницах {sorted(tofu)}"))

    if slide_mode:
        if len(footer_y) <= 2:
            ok(f"колонтитул на единой высоте y={sorted(footer_y)}")
        else:
            bad(f"разная высота колонтитулов: {sorted(footer_y)}")
    doc.close()


# ------------------------------------------------- 3. индивидуальное задание
def qa_assignment():
    print("\n=== Индивидуальное задание ===")
    doc = fitz.open(ASSIGN_PDF)
    check(doc.page_count == 3, "страниц: 3")
    full = "".join(p.get_text() for p in doc)
    flat = " ".join(full.split())          # текст без переносов строк
    check("ОКИП-12209КЗНвр" in flat, "группа вписана")
    check("Арташина Анастасия Антоновна" in flat, "ФИО вписано")
    check(all(d in flat for d in
              ("06.07.2025", "08.07.2025", "11.07.2025", "12.07.2025")),
          "даты периодов на месте (06.07, 08.07–11.07, 12.07)")
    check("Период выполнения работ" in flat, "заголовок колонки периодов")
    check("Арташина А. А." in flat, "расшифровка подписи студента")
    check("пропускному режиму" not in flat, "шаблонная сноска удалена")
    check("Жданов" in flat, "блок декана/руководителя не тронут")

    # положение ключевых заливок (стр.1: таблица; стр.3: подпись)
    def find_line(needle):
        for page in doc:
            for b in page.get_text("dict")["blocks"]:
                for ln in b.get("lines", []):
                    t = "".join(sp["text"] for sp in ln["spans"])
                    if needle in t:
                        return page.number + 1, ln["bbox"]
        return None, None

    checks = [
        ("ОКИП-12209КЗНвр", 1, 300, 325, "группа"),
        ("Арташина Анастасия Антоновна", 1, 340, 365, "ФИО"),
        ("06.07.2025", 1, 415, 435, "дата 1"),
        ("Арташина А. А.", 3, 380, 410, "расшифровка"),
    ]
    for needle, want_page, y0, y1, name in checks:
        pno, bb = find_line(needle)
        if bb is None:
            bad(f"{name}: «{needle}» не найден")
            continue
        check(pno == want_page and y0 - 8 <= bb[1] <= y1 + 4 and bb[0] > 100,
              f"{name} на своей строке (стр.{pno}, y={bb[1]:.0f}, x={bb[0]:.0f})")

    sig = [im for page in doc for im in page.get_image_info()
           if abs(im["bbox"][0] - 345) < 6 and abs(im["bbox"][1] - 353) < 6
           and im["bbox"][2] - im["bbox"][0] > 60]
    check(bool(sig), f"подпись-картинка на строке «получил» (стр.3, {len(sig)} шт.)")
    check("12.07.2025" in doc[2].get_text(),
          "дата 12.07.2025 на странице 3")

    # страницы в полях, шрифты встроены
    for i, page in enumerate(doc, 1):
        W, H = page.rect.width, page.rect.height
        for b in page.get_text("blocks"):
            if not b[4].strip():
                continue
            if b[0] < 4 or b[1] < 4 or b[2] > W - 4 or b[3] > H - 4:
                bad(f"задание стр.{i}: текст вне полей {tuple(round(v) for v in b[:4])}")
    # встроенный шрифт ИЛИ встроенный одноимённый «близнец» (в PDF бывает
    # пара объектов) ИЛИ базовая гарнитура, заменяемая метрически
    embedded_names, all_names = set(), set()
    for page in doc:
        for f in page.get_fonts():
            xref, basefont = f[0], f[3]
            all_names.add(basefont)
            *_, buf = doc.extract_font(xref)
            if buf:
                embedded_names.add(basefont)
    base_ok = ("Arial", "Helvetica", "Times", "Courier")
    unresolved = [n for n in all_names
                  if n not in embedded_names
                  and not any(n.startswith(b) for b in base_ok)
                  and not any(e.startswith(n.split(",")[0]) for e in embedded_names)]
    check(not unresolved, f"шрифты задания встроены/заменяемы ({len(all_names)} имен)"
          + ("" if not unresolved else f", проблема: {unresolved}"))
    doc.close()


# --------------------------------------------------------------- 4. комплект
def qa_kit():
    print("\n=== Комплект для LMS ===")
    doc = fitz.open(KIT_PDF)
    check(doc.page_count == 31, "страниц: 31 (3 + 28)")
    t0, t3 = doc[0].get_text(), doc[3].get_text()
    check("ИНДИВИДУАЛЬНОЕ" in t0.upper(), "стр.1 — задание")
    check("СИНЕРГИЯ" in t3.upper(), "стр.4 — начало отчёта")
    sizes = {(round(p.rect.width), round(p.rect.height)) for p in doc}
    check(len(sizes) == 2, f"форматы: {sorted(sizes)} (задание + слайды)")
    doc.close()


def main():
    qa_pptx()
    qa_pdf(REPORT_PDF, "PDF отчёта", 28, slide_mode=True)
    # ИЗ и комплект лежат вне репозитория (сдаются в LMS) — проверяем,
    # если файлы есть
    if os.path.exists(ASSIGN_PDF):
        qa_assignment()
    else:
        print("\n=== Индивидуальное задание: пропущено (нет в репозитории) ===")
    if os.path.exists(KIT_PDF):
        qa_kit()
    else:
        print("\n=== Комплект для LMS: пропущено (нет в репозитории) ===")
    print(f"\nИТОГ QA: пройдено={PASS} провалено={FAIL}")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
