#!/usr/bin/env python3
"""
2.1. Анализ данных в экономике с использованием Python.

Задача: исследовать влияние рекламных бюджетов (TV, radio, newspaper)
на объём продаж (sales) и построить модель зависимости.

Источник данных: реальный набор ISLR «Advertising»
(200 наблюдений, тыс. долл. бюджета и тыс. ед. продаж).
Файл data/Advertising.csv поставляется вместе с проектом.

Запуск: python3 analysis.py [файл.csv] [каталог_вывода]
Каталог по умолчанию — results/; тесты передают временный каталог,
чтобы не затирать реальные результаты.

Сторонние библиотеки: numpy, scipy, matplotlib.
"""

import csv
import json
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "Advertising.csv")
RES = os.path.join(HERE, "results")
os.makedirs(RES, exist_ok=True)

# Сигналы-факторы и целевая переменная
FEATURES = ["TV", "radio", "newspaper"]
TARGET = "sales"


class DataError(Exception):
    """Ошибка входных данных — выводится понятным сообщением, без traceback."""


def load_data(path):
    """Чтение CSV без внешних зависимостей (только стандартный csv).

    Граничные случаи: отсутствующий или пустой файл, пустые ячейки
    (пропуски кодируются как NaN), нечисловые и «рваные» строки —
    обрабатываются штатно с сообщением об ошибке.
    """
    if not os.path.exists(path):
        raise DataError(f"файл данных не найден: {path}")
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header is None:
            raise DataError("файл пуст — отсутствует строка заголовков")
        width = len(header)
        # первая колонка — порядковый номер, отбрасываем
        for r in reader:
            if not r or all(v.strip() == "" for v in r):
                continue
            if len(r) != width:
                raise DataError(
                    f"строка содержит {len(r)} полей, ожидалось {width}")
            vals = []
            for x in r[1:]:
                x = x.strip()
                if x == "":
                    vals.append(np.nan)          # пропуск -> NaN
                    continue
                try:
                    vals.append(float(x))
                except ValueError:
                    raise DataError(f"нечисловое значение в данных: {x!r}")
            rows.append(vals)
    if not rows:
        raise DataError("в файле нет ни одной строки данных")
    try:
        return np.array(rows, dtype=float)
    except ValueError:
        raise DataError("строки файла имеют разную длину")


def describe(x):
    """Описательная статистика одного признака."""
    return {
        "n": int(x.size),
        "mean": float(np.mean(x)),
        "std": float(np.std(x, ddof=1)),
        "min": float(np.min(x)),
        "p25": float(np.percentile(x, 25)),
        "median": float(np.median(x)),
        "p75": float(np.percentile(x, 75)),
        "max": float(np.max(x)),
    }


def corr_matrix(data, cols):
    """Матрица коэффициентов корреляции Пирсона."""
    return np.corrcoef(data.T)


def ols(X, y):
    """МНК-регрессия с расчётом статистики значимости.

    X уже содержит столбец единиц (свободный член).
    Возвращает словарь с коэффициентами, R^2, ошибками и p-значениями.
    """
    n, k = X.shape
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    y_hat = X @ beta
    resid = y - y_hat
    sse = float(resid @ resid)
    sst = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - sse / sst
    adj_r2 = 1 - (1 - r2) * (n - 1) / (n - k)
    sigma2 = sse / (n - k)
    # ковариационная матрица оценок
    try:
        xtx_inv = np.linalg.inv(X.T @ X)
    except np.linalg.LinAlgError:
        raise DataError("вырожденная матрица — недостаточно наблюдений "
                        "или признаки линейно зависимы")
    se = np.sqrt(np.diag(sigma2 * xtx_inv))
    t_vals = beta / se
    p_vals = 2 * (1 - stats.t.cdf(np.abs(t_vals), df=n - k))
    rmse = float(np.sqrt(sse / n))
    return {
        "beta": beta.tolist(),
        "se": se.tolist(),
        "t": t_vals.tolist(),
        "p": p_vals.tolist(),
        "r2": float(r2),
        "adj_r2": float(adj_r2),
        "rmse": rmse,
        "n": int(n),
        "k": int(k),
    }


def fmt(v, d=4):
    return f"{v:.{d}f}"


def main(path=DATA, out=RES):
    os.makedirs(out, exist_ok=True)
    data = load_data(path)
    if data.shape[1] != 4:
        raise DataError(
            f"ожидалось 4 числовых столбца (TV, radio, newspaper, sales), "
            f"найдено {data.shape[1]}")
    n_missing = int(np.isnan(data).sum())
    n_raw = data.shape[0]
    if n_missing:
        data = data[~np.isnan(data).any(axis=1)]
        if data.shape[0] == 0:
            raise DataError("после удаления пропусков не осталось данных")
    cols = ["TV", "radio", "newspaper", "sales"]
    df = {c: data[:, i] for i, c in enumerate(cols)}

    print("=" * 64)
    print("2.1 АНАЛИЗ ДАННЫХ В ЭКОНОМИКЕ (Python)")
    print("=" * 64)
    print(f"Загружено наблюдений: {data.shape[0]}, признаков: {data.shape[1]}")
    print(f"Пропущенных значений: {n_missing}"
          + (f" (исключено строк с пропусками: {n_raw - data.shape[0]})"
             if n_missing else ""))

    # 1. Описательная статистика
    print("\n--- 1. Описательная статистика ---")
    stats_tbl = {c: describe(df[c]) for c in cols}
    header = f"{'признак':<10}{'n':>5}{'среднее':>10}{'ст.откл':>10}{'мин':>9}{'медиана':>10}{'макс':>9}"
    print(header)
    for c in cols:
        s = stats_tbl[c]
        print(f"{c:<10}{s['n']:>5}{s['mean']:>10.2f}{s['std']:>10.2f}{s['min']:>9.2f}{s['median']:>10.2f}{s['max']:>9.2f}")

    # 2. Корреляционный анализ
    print("\n--- 2. Корреляция Пирсона ---")
    R = corr_matrix(data, cols)
    print("        " + "".join(f"{c:>10}" for c in cols))
    for i, c in enumerate(cols):
        print(f"{c:>7}" + "".join(f"{R[i, j]:>10.3f}" for j in range(len(cols))))

    # 3. Множественная линейная регрессия sales ~ TV + radio + newspaper
    print("\n--- 3. Множественная линейная регрессия ---")
    X = np.column_stack([np.ones(data.shape[0]), df["TV"], df["radio"], df["newspaper"]])
    y = df["sales"]
    reg = ols(X, y)
    names = ["(свободный член)", "TV", "radio", "newspaper"]
    print(f"{'коэффициент':<18}{'оценка':>10}{'ст.ош':>9}{'t':>9}{'p-знач':>10}")
    for nm, b, se, t, p in zip(names, reg["beta"], reg["se"], reg["t"], reg["p"]):
        print(f"{nm:<18}{b:>10.4f}{se:>9.4f}{t:>9.2f}{p:>10.4g}")
    print(f"\nR^2 = {reg['r2']:.4f}   R^2_скорр = {reg['adj_r2']:.4f}   RMSE = {reg['rmse']:.4f}")

    # 4. Простая регрессия sales ~ TV (для наглядного графика)
    X1 = np.column_stack([np.ones(data.shape[0]), df["TV"]])
    reg1 = ols(X1, y)
    print(f"\nПростая модель sales ~ TV: sales = {reg1['beta'][0]:.4f} + {reg1['beta'][1]:.6f}*TV")
    print(f"  R^2 = {reg1['r2']:.4f}")

    # ---------- ВИЗУАЛИЗАЦИЯ ----------
    plt.rcParams.update({"font.size": 11, "figure.dpi": 130, "axes.grid": True,
                         "grid.alpha": 0.3, "axes.axisbelow": True})

    # Рис. А. Тепловая карта корреляций
    fig, ax = plt.subplots(figsize=(5.6, 4.8))
    im = ax.imshow(R, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(cols))); ax.set_yticks(range(len(cols)))
    ax.set_xticklabels(cols, rotation=30, ha="right"); ax.set_yticklabels(cols)
    for i in range(len(cols)):
        for j in range(len(cols)):
            ax.text(j, i, f"{R[i, j]:.2f}", ha="center", va="center",
                    color="black", fontsize=10)
    ax.set_title("Корреляционная матрица (Пирсон)")
    fig.colorbar(im, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "correlation_matrix.png"))
    plt.close(fig)

    # Рис. Б. Диаграммы рассеяния факторов vs продаж
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, feat in zip(axes, FEATURES):
        ax.scatter(df[feat], y, s=14, alpha=0.6, color="#1f4e79")
        ax.set_xlabel(feat); ax.set_ylabel("sales")
        r = np.corrcoef(df[feat], y)[0, 1]
        ax.set_title(f"r = {r:.2f}")
    fig.suptitle("Зависимость продаж от рекламных бюджетов", y=1.02)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "scatter_factors.png"), bbox_inches="tight")
    plt.close(fig)

    # Рис. В. Регрессия sales ~ TV с линией тренда
    fig, ax = plt.subplots(figsize=(6.2, 4.6))
    ax.scatter(df["TV"], y, s=16, alpha=0.6, color="#1f4e79", label="наблюдения")
    xs = np.linspace(df["TV"].min(), df["TV"].max(), 50)
    ax.plot(xs, reg1["beta"][0] + reg1["beta"][1] * xs, color="#c00000",
            lw=2, label=f"линия регрессии (R²={reg1['r2']:.2f})")
    ax.set_xlabel("TV (тыс. долл.)"); ax.set_ylabel("sales (тыс. ед.)")
    ax.set_title("Влияние ТВ-рекламы на продажи")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(out, "regression_tv.png"))
    plt.close(fig)

    # Рис. Г. Фактические vs предсказанные (множественная модель)
    y_hat = X @ np.array(reg["beta"])
    fig, ax = plt.subplots(figsize=(6.2, 4.6))
    ax.scatter(y, y_hat, s=16, alpha=0.6, color="#1f4e79")
    lims = [min(y.min(), y_hat.min()), max(y.max(), y_hat.max())]
    ax.plot(lims, lims, color="#c00000", lw=2, ls="--", label="идеальное совпадение")
    ax.set_xlabel("фактические продажи"); ax.set_ylabel("предсказанные продажи")
    ax.set_title("Множественная модель: факт vs прогноз")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fitted_vs_actual.png"))
    plt.close(fig)

    # Рис. Д. Столбчатая диаграмма стандартизированных коэффициентов
    std_coef = np.array(reg["beta"][1:]) * np.std(X[:, 1:], axis=0) / np.std(y)
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    bars = ax.bar(FEATURES, std_coef, color=["#1f4e79", "#2e75b6", "#9dc3e6"])
    for b, v in zip(bars, std_coef):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.2f}",
                ha="center", va="bottom" if v >= 0 else "top")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_ylabel("стандартиз. коэффициент")
    ax.set_title("Вклад факторов в продажи (стандартиз.)")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "std_coefficients.png"))
    plt.close(fig)

    # ---------- СОХРАНЕНИЕ МЕТРИК ----------
    metrics = {
        "n": int(data.shape[0]),
        "missing": n_missing,
        "stats": stats_tbl,
        "correlation": {c: {c2: float(R[i, j]) for j, c2 in enumerate(cols)}
                        for i, c in enumerate(cols)},
        "regression": {
            "names": names,
            "beta": reg["beta"], "se": reg["se"], "t": reg["t"], "p": reg["p"],
            "r2": reg["r2"], "adj_r2": reg["adj_r2"], "rmse": reg["rmse"],
        },
        "regression_tv": {"beta0": reg1["beta"][0], "beta1": reg1["beta"][1],
                          "r2": reg1["r2"]},
    }
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(f"\nГрафики и метрики сохранены в каталоге {out}")

    # Краткий вывод для отчёта
    print("\n--- ВЫВОДЫ ---")
    print("1. Продажи сильнее всего коррелируют с ТВ-рекламой и радио.")
    print("2. Вклад newspaper статистически не значим (p > 0.05).")
    print(f"3. Модель объясняет {reg['r2'] * 100:.1f}% дисперсии продаж (R²={reg['r2']:.3f}).")


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) > 1 else DATA,
             sys.argv[2] if len(sys.argv) > 2 else RES)
    except DataError as exc:
        print(f"ОШИБКА ДАННЫХ: {exc}", file=sys.stderr)
        sys.exit(1)
