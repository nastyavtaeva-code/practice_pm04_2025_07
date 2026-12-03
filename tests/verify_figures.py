#!/usr/bin/env python3
"""Проверка отчёта: графики Рис. 5 и Рис. 6 в PPTX — реальные.

Извлекает встроенные картинки, находит те, чей размер совпадает с
свежесгенерированными results/correlation_matrix.png (728×624) и
results/fitted_vs_actual.png (806×598), и сравнивает пиксель в пиксель.
Допустимое отклонение — 1 % пикселей. Дополнительно печатает ключевые
числа из metrics.json, чтобы значения на подписи к Рис. 5 можно было
сверить с реальным прогоном.

Запуск:  python3 tests/verify_figures.py [путь/к/отчёту.pptx]
Код возврата: 0 — все проверки пройдены, 1 — есть расхождения.
"""
import json
import os
import sys

from PIL import Image
from pptx import Presentation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# «ё» в имени файла разными ОС записывается по-разному (NFC/NFD) — берём первый .pptx
PPTX = next(os.path.join(ROOT, "02_report", f)
            for f in sorted(os.listdir(os.path.join(ROOT, "02_report")))
            if f.endswith(".pptx"))(ROOT, "02_report", "отчёт_ПМ04_Арташина.pptx")
RESULTS = os.path.join(ROOT, "src", "2.1_python_analysis", "results")
METRICS = os.path.join(RESULTS, "metrics.json")
TOL = 0.01  # 1 % пикселей


def embedded_images(pptx_path):
    """[(native_w, native_h, blob_bytes)] для всех картинок отчёта."""
    prs = Presentation(pptx_path)
    out = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.shape_type == 13:  # PICTURE
                img = shape.image
                w, h = img.size
                out.append((w, h, img.blob))
    return out


def diff_ratio(blob, ref_path):
    """Доля пикселей, отличающихся больше чем на 8/255 по любому каналу."""
    import io
    a = Image.open(io.BytesIO(blob)).convert("RGB")
    b = Image.open(ref_path).convert("RGB")
    if a.size != b.size:
        return None  # размеры не совпали — это не тот график
    pa, pb = a.load(), b.load()
    w, h = a.size
    bad = 0
    for y in range(h):
        for x in range(w):
            r1, g1, b1 = pa[x, y]
            r2, g2, b2 = pb[x, y]
            if (abs(r1 - r2) > 8 or abs(g1 - g2) > 8
                    or abs(b1 - b2) > 8):
                bad += 1
    return bad / (w * h)


def main():
    pptx = sys.argv[1] if len(sys.argv) > 1 else PPTX
    if not os.path.exists(pptx):
        print(f"FAIL: нет файла отчёта {pptx}")
        return 1
    fails = 0
    imgs = embedded_images(pptx)
    print(f"Встроенных картинок в отчёте: {len(imgs)}")

    targets = [
        ("Рис. 5 (матрица корреляций)", "correlation_matrix.png"),
        ("Рис. 6 (фактические и предсказанные)", "fitted_vs_actual.png"),
    ]
    for title, fname in targets:
        ref = os.path.join(RESULTS, fname)
        if not os.path.exists(ref):
            print(f"FAIL {title}: нет свежего {ref}")
            fails += 1
            continue
        ref_size = Image.open(ref).size
        matched = False
        for w, h, blob in imgs:
            if (w, h) != ref_size:
                continue
            ratio = diff_ratio(blob, ref)
            if ratio is None:
                continue
            matched = True
            status = "OK" if ratio <= TOL else "FAIL"
            if status == "FAIL":
                fails += 1
            print(f"{status} {title}: {w}×{h}, отклонение "
                  f"{ratio * 100:.3f} % (допуск {TOL * 100:.0f} %)")
            break
        if not matched:
            print(f"FAIL {title}: в PPTX нет картинки {ref_size[0]}×"
                  f"{ref_size[1]}")
            fails += 1

    # числа Рис. 5 — из свежего metrics.json
    if os.path.exists(METRICS):
        m = json.load(open(METRICS, encoding="utf-8"))
        corr = m.get("correlation", {})
        tv = corr.get("TV", {}).get("sales", 0.0)
        radio = corr.get("radio", {}).get("sales", 0.0)
        news = corr.get("newspaper", {}).get("sales", 0.0)
        r2 = m.get("regression", {}).get("r2", 0.0)
        print(f"Числа Рис. 5 из metrics.json: TV={tv:.2f} "
              f"radio={radio:.2f} newspaper={news:.2f}; "
              f"n={m.get('n')}, R²={r2:.3f}")
        ok_nums = (abs(tv - 0.78) < 0.01
                   and abs(radio - 0.58) < 0.01
                   and abs(news - 0.23) < 0.01
                   and m.get("n") == 200)
        if not ok_nums:
            print("FAIL: числа корреляции не совпадают с ожидаемыми "
                  "(0.78 / 0.58 / 0.23, n=200)")
            fails += 1
        else:
            print("OK   числа корреляции и n соответствуют реальному "
                  "прогону")
    else:
        print(f"FAIL: нет {METRICS}")
        fails += 1

    print(f"\nИТОГ verify_figures: {'все проверки пройдены' if not fails else f'провалов: {fails}'}")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
