#!/usr/bin/env bash
# Автотесты динамического приложения 2.4 (PHP + HTML + CSS):
# регистрация/вход, CSRF, XSS-экранирование, фильтры, граничные случаи.
# Запуск: bash tests/test_2_4_app.sh
set -u
cd "$(dirname "$0")/../src/2.4_php_html_css"
rm -f tasks.db
php -S localhost:8084 >/tmp/t24.log 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null' EXIT
for i in $(seq 1 20); do curl -s -o /dev/null localhost:8084/login.php && break; sleep 0.3; done
B="http://localhost:8084"
J=$(mktemp); trap 'kill $SRV 2>/dev/null; rm -f $J' EXIT
pass=0; fail=0
chk() {
  local want="$1" desc="$2"; shift 2
  local code
  code=$(curl -s -o /tmp/t24_body -w "%{http_code}" "$@")
  if [ "$code" = "$want" ]; then pass=$((pass+1)); echo "  OK  [$code] $desc"
  else fail=$((fail+1)); echo "  FAIL[$code≠$want] $desc"; fi
}
has() { # has <подстрока> <описание>
  if grep -q "$1" /tmp/t24_body; then pass=$((pass+1)); echo "  OK  [body] $2"
  else fail=$((fail+1)); echo "  FAIL[body] $2"; fi
}

# без входа — редирект
chk 302 "ГРАНИЦА:.index без входа -> login" $B/index.php

# регистрация
CSRF=$(curl -s -c $J $B/register.php | grep -o '[a-f0-9]\{32\}' | head -1)
chk 200 "GET: форма регистрации" -b $J -c $J $B/register.php
curl -s -b $J -c $J -o /tmp/t24_body -X POST $B/register.php \
     -d "csrf=$CSRF&login=anastasia&password=secret123&password2=secret999"
has "Пароли не совпадают" "ГРАНИЦА: разные пароли"
chk 302 "POST: регистрация успешна" -b $J -c $J -X POST $B/register.php \
     -d "csrf=$CSRF&login=anastasia&password=secret123&password2=secret123"
curl -s -b $J -c $J -o /tmp/t24_body -X POST $B/register.php \
     -d "csrf=$CSRF&login=anastasia&password=secret123&password2=secret123"
has "уже существует" "ГРАНИЦА: дубликат логина"

# вход
rm -f $J; CSRF=$(curl -s -c $J $B/login.php | grep -o '[a-f0-9]\{32\}' | head -1)
curl -s -b $J -c $J -o /tmp/t24_body -X POST $B/login.php \
     -d "csrf=$CSRF&login=anastasia&password=wrong"
has "Неверный логин или пароль" "ГРАНИЦА: неверный пароль"
curl -s -b $J -c $J -o /tmp/t24_body -X POST $B/login.php \
     -d "csrf=$CSRF&login=anastasia&password=secret123"
grep -q "index.php" <<<"$(curl -s -o /dev/null -w '%{redirect_url}' -b $J -c $J -X POST $B/login.php -d "csrf=$CSRF&login=anastasia&password=secret123")" \
  && { pass=$((pass+1)); echo "  OK  [redir] вход -> index"; } \
  || { fail=$((fail+1)); echo "  FAIL[redir] вход -> index"; }

# задачи через формы
CSRF=$(curl -s -b $J $B/task_form.php | grep -o '[a-f0-9]\{32\}' | head -1)
curl -s -b $J -o /dev/null -X POST $B/task_form.php \
     --data-urlencode "csrf=$CSRF" --data-urlencode "title=Сдать отчёт" \
     --data-urlencode "priority=high" --data-urlencode "status=active" \
     --data-urlencode "due_date=2025-07-12"
curl -s -b $J -o /dev/null -X POST $B/task_form.php \
     --data-urlencode "csrf=$CSRF" --data-urlencode "title=Прочитать методичку" \
     --data-urlencode "priority=low" --data-urlencode "status=done"
curl -s -b $J -o /tmp/t24_body -X POST $B/task_form.php \
     --data-urlencode "csrf=$CSRF" \
     --data-urlencode "title=<script>alert(1)</script>" \
     --data-urlencode "priority=normal" --data-urlencode "status=active"

curl -s -b $J $B/index.php -o /tmp/t24_body
grep -q "Сдать отчёт" /tmp/t24_body && { pass=$((pass+1)); echo "  OK  [body] список содержит задачу"; } \
  || { fail=$((fail+1)); echo "  FAIL[body] список содержит задачу"; }
grep -q "&lt;script&gt;alert(1)&lt;/script&gt;" /tmp/t24_body \
  && { pass=$((pass+1)); echo "  OK  [body] XSS экранирован"; } \
  || { fail=$((fail+1)); echo "  FAIL[body] XSS экранирован"; }
grep -q "<script>alert(1)" /tmp/t24_body \
  && { fail=$((fail+1)); echo "  FAIL[body] сырой script в разметке!"; } \
  || { pass=$((pass+1)); echo "  OK  [body] сырого script нет"; }

# валидация
curl -s -b $J -o /tmp/t24_body -X POST $B/task_form.php -d "csrf=$CSRF&title=&priority=normal&status=active"
has "Название задачи обязательно" "ГРАНИЦА: пустое название"
curl -s -b $J -o /tmp/t24_body -X POST $B/task_form.php \
     --data-urlencode "csrf=$CSRF" --data-urlencode "title=X" \
     --data-urlencode "priority=normal" --data-urlencode "status=active" \
     --data-urlencode "due_date=12.07.2025"
has "формате ГГГГ-ММ-ДД" "ГРАНИЦА: неверный формат даты"

# граничные случаи идентификаторов и фильтров
chk 302 "ГРАНИЦА: несуществующий id задачи -> редирект" -b $J "$B/task_form.php?id=999"
chk 200 "ГРАНИЦА: фильтр-мусор не ломает страницу" -b $J \
    "$B/index.php?status=%3Cb%3Ex%3C%2Fb%3E&priority=zzz&sort=hack"
curl -s -b $J "$B/index.php?q=%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E" -o /tmp/t24_body
grep -q "&lt;img" /tmp/t24_body && ! grep -q "<img src=x" /tmp/t24_body \
  && { pass=$((pass+1)); echo "  OK  [body] XSS в поиске экранирован"; } \
  || { fail=$((fail+1)); echo "  FAIL[body] XSS в поиске экранирован"; }

# фильтры и поиск
curl -s -b $J "$B/index.php?status=done" -o /tmp/t24_body
grep -q "Прочитать методичку" /tmp/t24_body && ! grep -q "Сдать отчёт" /tmp/t24_body \
  && { pass=$((pass+1)); echo "  OK  [body] фильтр status=done"; } \
  || { fail=$((fail+1)); echo "  FAIL[body] фильтр status=done"; }
curl -s -b $J "$B/index.php?q=%D0%BE%D1%82%D1%87%D1%91%D1%82" -o /tmp/t24_body
grep -q "Сдать отчёт" /tmp/t24_body && ! grep -q "Прочитать методичку" /tmp/t24_body \
  && { pass=$((pass+1)); echo "  OK  [body] поиск q=отчёт"; } \
  || { fail=$((fail+1)); echo "  FAIL[body] поиск q=отчёт"; }

# CSRF: удаление без токена не срабатывает
curl -s -b $J -o /dev/null -X POST $B/delete.php -d "id=1"
curl -s -b $J "$B/index.php" -o /tmp/t24_body
grep -q "Сдать отчёт" /tmp/t24_body \
  && { pass=$((pass+1)); echo "  OK  [body] DELETE без CSRF отклонён"; } \
  || { fail=$((fail+1)); echo "  FAIL[body] DELETE без CSRF отклонён"; }

# выход
curl -s -b $J -c $J -o /dev/null $B/logout.php
chk 302 "после logout защищённая страница -> login" -b $J $B/index.php

echo "ИТОГ 2.4: пройдено=$pass провалено=$fail"
[ "$fail" -eq 0 ]
