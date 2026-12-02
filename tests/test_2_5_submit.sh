#!/usr/bin/env bash
# Автотесты приёма формы 2.5 (React -> PHP submit.php):
# методы, JSON, серверная валидация, сохранение, граничные случаи.
# Запуск: bash tests/test_2_5_submit.sh
set -u
cd "$(dirname "$0")/../src/2.5_react_html_css"
rm -f feedback.db
php -S localhost:8085 router.php >/tmp/t25.log 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null' EXIT
for i in $(seq 1 20); do curl -s -o /dev/null localhost:8085/ && break; sleep 0.3; done
B="http://localhost:8085"
pass=0; fail=0
chk() {
  local want="$1" desc="$2"; shift 2
  local code
  code=$(curl -s -o /tmp/t25_body -w "%{http_code}" "$@")
  if [ "$code" = "$want" ]; then pass=$((pass+1)); echo "  OK  [$code] $desc"
  else fail=$((fail+1)); echo "  FAIL[$code≠$want] $desc"; fi
}
has() {
  if grep -q "$1" /tmp/t25_body; then pass=$((pass+1)); echo "  OK  [body] $2"
  else fail=$((fail+1)); echo "  FAIL[body] $2"; fi
}

chk 200 "GET: страница приложения" $B/
chk 200 "GET: сборка JS отдаётся" $B/assets/index-$(curl -s $B/ | grep -o 'index-[^"]*\.js' | head -1 | sed 's/index-//')
chk 405 "ГРАНИЦА: GET /submit.php запрещён" $B/submit.php
chk 400 "ГРАНИЦА: тело не JSON" -X POST $B/submit.php \
    -H 'Content-Type: application/json' -d 'not-json'
chk 422 "ГРАНИЦА: все поля пусты" -X POST $B/submit.php \
    -H 'Content-Type: application/json' -d '{}'
chk 422 "ГРАНИЦА: плохой e-mail, короткое сообщение, нет согласия" -X POST $B/submit.php \
    -H 'Content-Type: application/json' \
    -d '{"name":"Анастасия","email":"not-an-email","topic":"code","message":"коротко","agree":false}'
has "Некорректный e-mail" "сообщение об e-mail"
has "Сообщение — минимум 10 символов" "сообщение о длине"
has "согласие" "сообщение о согласии"
chk 422 "ГРАНИЦА: недопустимая тема" -X POST $B/submit.php \
    -H 'Content-Type: application/json' \
    -d '{"name":"Анастасия","email":"a@b.ru","topic":"hack","message":"достаточно длинное сообщение","agree":true}'
chk 422 "ГРАНИЦА: сообщение 501 символ" -X POST $B/submit.php \
    -H 'Content-Type: application/json' \
    -d "{\"name\":\"Анастасия\",\"email\":\"a@b.ru\",\"topic\":\"other\",\"message\":\"$(printf 'ы%.0s' {1..501})\",\"agree\":true}"
chk 200 "POST: корректное обращение" -X POST $B/submit.php \
    -H 'Content-Type: application/json' \
    -d '{"name":"Анастасия","email":"anastasia@example.com","topic":"practice","message":"Подскажите, пожалуйста, сроки сдачи отчёта по ПМ.04?","agree":true}'
has '"ok":true' "ответ ok:true с id"
chk 404 "ГРАНИЦА: неизвестный путь" $B/nothing.html

# данные реально в базе (в тесте отправлено одно корректное обращение)
php -r '$db=new PDO("sqlite:feedback.db"); $n=$db->query("SELECT COUNT(*) FROM feedback")->fetchColumn(); echo $n;' \
  | grep -q 1 && { pass=$((pass+1)); echo "  OK  [db] запись сохранена в SQLite"; } \
  || { fail=$((fail+1)); echo "  FAIL[db] запись в SQLite"; }

echo "ИТОГ 2.5: пройдено=$pass провалено=$fail"
[ "$fail" -eq 0 ]
