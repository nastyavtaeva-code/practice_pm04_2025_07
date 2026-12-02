#!/usr/bin/env bash
# Автотесты анализа данных 2.1 (Python): корректный запуск на реальных
# данных и граничные случаи входного файла — пустой файл, пропуски,
# нечисловые значения, неверная структура, вырожденная матрица.
# Запуск: bash tests/test_2_1_analysis.sh
set -u
cd "$(dirname "$0")/../src/2.1_python_analysis"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
OUT="$TMP/out"          # все прогоны пишутся СЮДА, results/ не трогаем
mkdir -p "$OUT"
pass=0; fail=0

ok()   { pass=$((pass+1)); echo "  OK  $1"; }
bad()  { fail=$((fail+1)); echo "  FAIL $1"; }

run() { # run <файл> — код выхода; stdout/stderr в /tmp/t21_*, вывод в $OUT
  python3 analysis.py "$1" "$OUT" >/tmp/t21_out 2>/tmp/t21_err
  echo $?
}

# ---------- 1. корректный CSV (штатные данные проекта) ----------
code=$(run data/Advertising.csv)
[ "$code" = "0" ] && ok "ШТАТНЫЙ: запуск на Advertising.csv завершился успешно" \
                  || bad "ШТАТНЫЙ: exit=$code"
grep -q "Загружено наблюдений: 200" /tmp/t21_out \
  && ok "ШТАТНЫЙ: загружено 200 наблюдений" || bad "ШТАТНЫЙ: нет строки о 200 наблюдениях"
grep -q "Пропущенных значений: 0" /tmp/t21_out \
  && ok "ШТАТНЫЙ: пропусков нет" || bad "ШТАТНЫЙ: нет строки о пропусках"
grep -q '"r2": 0.89' "$OUT/metrics.json" \
  && ok "ШТАТНЫЙ: metrics.json содержит R² ≈ 0,897" || bad "ШТАТНЫЙ: R² не найден в metrics.json"
n_png=$(find "$OUT" -name '*.png' | wc -l)
[ "$n_png" -ge 5 ] && ok "ШТАТНЫЙ: сохранено графиков ($n_png ≥ 5)" \
                   || bad "ШТАТНЫЙ: графиков всего $n_png"

# ---------- 2. пустой файл ----------
: > "$TMP/empty.csv"
code=$(run "$TMP/empty.csv")
[ "$code" = "1" ] && ok "ГРАНИЦА: пустой файл -> exit 1" || bad "ГРАНИЦА: пустой файл exit=$code"
grep -q "файл пуст" /tmp/t21_err && ok "ГРАНИЦА: пустой файл -> понятное сообщение" \
                                 || bad "ГРАНИЦА: пустой файл: сообщения нет"

# ---------- 3. отсутствующий файл ----------
code=$(run "$TMP/no_such_file.csv")
[ "$code" = "1" ] && grep -q "не найден" /tmp/t21_err \
  && ok "ГРАНИЦА: нет файла -> exit 1 + сообщение" || bad "ГРАНИЦА: нет файла"

# ---------- 4. пропуски в данных (пустые ячейки) ----------
python3 - <<'PY' > "$TMP/gaps.csv"
import random
random.seed(42)
rows = ["index,TV,radio,newspaper,sales"]
for i in range(1, 21):
    tv, radio, news = (random.randint(1, 200) for _ in range(3))
    sales = round(3 + 0.05*tv + 0.2*radio + random.uniform(-1, 1), 2)
    if i in (3, 17):
        radio = ""            # два пропуска
    rows.append(f"{i},{tv},{radio},{news},{sales}")
print("\n".join(rows))
PY
code=$(run "$TMP/gaps.csv")
[ "$code" = "0" ] && ok "ГРАНИЦА: файл с пропусками -> exit 0" || bad "ГРАНИЦА: пропуски exit=$code"
grep -q "исключено строк с пропусками: 2" /tmp/t21_out \
  && ok "ГРАНИЦА: пропуски подсчитаны и строки исключены (2)" || bad "ГРАНИЦА: учёт пропусков"
grep -q "Загружено наблюдений: 18" /tmp/t21_out \
  && ok "ГРАНИЦА: в расчёт вошло 18 полных строк" || bad "ГРАНИЦА: число строк после чистки"

# ---------- 5. пропуски во всех строках ----------
printf 'index,TV,radio,newspaper,sales\n1,,,,\n2,,,,\n' > "$TMP/allnan.csv"
code=$(run "$TMP/allnan.csv")
[ "$code" = "1" ] && grep -q "не осталось данных" /tmp/t21_err \
  && ok "ГРАНИЦА: только пропуски -> exit 1 + сообщение" || bad "ГРАНИЦА: только пропуски"

# ---------- 6. нечисловое значение ----------
printf 'index,TV,radio,newspaper,sales\n1,1,2,3,abc\n' > "$TMP/bad.csv"
code=$(run "$TMP/bad.csv")
[ "$code" = "1" ] && grep -q "нечисловое" /tmp/t21_err \
  && ok "ГРАНИЦА: нечисловое значение -> exit 1 + сообщение" || bad "ГРАНИЦА: нечисловое значение"

# ---------- 7. неверное число столбцов ----------
printf 'index,TV,radio\n1,2,3\n' > "$TMP/narrow.csv"
code=$(run "$TMP/narrow.csv")
[ "$code" = "1" ] && grep -q "найдено 2" /tmp/t21_err \
  && ok "ГРАНИЦА: мало столбцов -> exit 1 + сообщение" || bad "ГРАНИЦА: мало столбцов"

# ---------- 8. вырожденная матрица (строго зависимые признаки) ----------
printf 'index,TV,radio,newspaper,sales\n1,1,1,1,1\n2,2,2,2,2\n3,3,3,3,3\n4,4,4,4,4\n5,5,5,5,5\n' > "$TMP/degen.csv"
code=$(run "$TMP/degen.csv")
[ "$code" = "1" ] && grep -q "вырожденная" /tmp/t21_err \
  && ok "ГРАНИЦА: вырожденная матрица -> exit 1 + сообщение" || bad "ГРАНИЦА: вырожденная матрица"

echo "ИТОГ 2.1: пройдено=$pass провалено=$fail"
[ "$fail" -eq 0 ]
