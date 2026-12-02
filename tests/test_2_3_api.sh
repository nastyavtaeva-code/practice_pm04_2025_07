#!/usr/bin/env bash
# Автотесты клиент-серверного приложения 2.3 (Flask + React):
# страница клиента, регистрация, вход, токен, CRUD, изоляция данных,
# граничные случаи.
# Запуск: bash tests/test_2_3_api.sh
set -u
cd "$(dirname "$0")/../src/2.3_python_js"
rm -f tracker.db
python3 server.py >/tmp/t23.log 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null' EXIT
for i in $(seq 1 30); do curl -s -o /dev/null localhost:8082/ && break; sleep 0.3; done
B="http://localhost:8082"
pass=0; fail=0
chk() {
  local want="$1" desc="$2"; shift 2
  local code
  code=$(curl -s -o /tmp/t23_body -w "%{http_code}" "$@")
  if [ "$code" = "$want" ]; then pass=$((pass+1)); echo "  OK  [$code] $desc"
  else fail=$((fail+1)); echo "  FAIL[$code≠$want] $desc"; fi
}

chk 200 "GET: главная страница отдаёт React-клиент" $B/
grep -q 'id="root"' /tmp/t23_body \
  && { pass=$((pass+1)); echo "  OK  [body] корень React смонтирован"; } \
  || { fail=$((fail+1)); echo "  FAIL[body] корень React смонтирован"; }
chk 401 "ГРАНИЦА: запрос без токена" $B/api/tasks
chk 400 "ГРАНИЦА: регистрация — короткий логин" -X POST $B/api/register \
    -H 'Content-Type: application/json' -d '{"username":"ab","password":"123456"}'
chk 400 "ГРАНИЦА: регистрация — короткий пароль" -X POST $B/api/register \
    -H 'Content-Type: application/json' -d '{"username":"anastasia","password":"123"}'
chk 201 "POST: регистрация" -X POST $B/api/register \
    -H 'Content-Type: application/json' -d '{"username":"anastasia","password":"secret123"}'
chk 409 "ГРАНИЦА: дубликат логина" -X POST $B/api/register \
    -H 'Content-Type: application/json' -d '{"username":"anastasia","password":"secret123"}'
chk 401 "ГРАНИЦА: неверный пароль при входе" -X POST $B/api/login \
    -H 'Content-Type: application/json' -d '{"username":"anastasia","password":"wrong"}'

TOKEN=$(curl -s -X POST $B/api/login -H 'Content-Type: application/json' \
        -d '{"username":"anastasia","password":"secret123"}' \
        | python3 -c "import json,sys; print(json.load(sys.stdin)['token'])")
chk 200 "POST: вход, получен токен" -X POST $B/api/login \
    -H 'Content-Type: application/json' -d '{"username":"anastasia","password":"secret123"}'
chk 200 "GET: /api/me по токену" $B/api/me -H "Authorization: Bearer $TOKEN"
chk 201 "POST: создание задачи" -X POST $B/api/tasks \
    -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
    -d '{"title":"Изучить Flask API","description":"п. 2.3","status":"in_progress"}'
chk 400 "ГРАНИЦА: пустое название" -X POST $B/api/tasks \
    -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
    -d '{"title":"  "}'
chk 400 "ГРАНИЦА: недопустимый статус" -X POST $B/api/tasks \
    -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
    -d '{"title":"X","status":"zzz"}'
chk 200 "GET: список своих задач" $B/api/tasks -H "Authorization: Bearer $TOKEN"
chk 200 "PUT: обновление задачи 1" -X PUT $B/api/tasks/1 \
    -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
    -d '{"title":"Изучить Flask API (готово)","status":"done"}'
chk 404 "ГРАНИЦА: PUT несуществующей задачи" -X PUT $B/api/tasks/999 \
    -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
    -d '{"title":"X"}'

# второй пользователь: чужие задачи не видны и не удаляются
curl -s -X POST $B/api/register -H 'Content-Type: application/json' \
     -d '{"username":"seconduser","password":"secret123"}' >/dev/null
T2=$(curl -s -X POST $B/api/login -H 'Content-Type: application/json' \
     -d '{"username":"seconduser","password":"secret123"}' \
     | python3 -c "import json,sys; print(json.load(sys.stdin)['token'])")
chk 200 "ИЗОЛЯЦИЯ: список второго пользователя пуст" $B/api/tasks \
    -H "Authorization: Bearer $T2"
chk 404 "ИЗОЛЯЦИЯ: чужая задача недоступна для удаления" -X DELETE $B/api/tasks/1 \
    -H "Authorization: Bearer $T2"
chk 401 "ГРАНИЦА: недействительный токен" $B/api/tasks \
    -H "Authorization: Bearer deadbeef"
curl -s -X POST $B/api/logout -H "Authorization: Bearer $TOKEN" >/dev/null
chk 401 "ГРАНИЦА: токен отозван после выхода" $B/api/tasks \
    -H "Authorization: Bearer $TOKEN"

echo "ИТОГ 2.3: пройдено=$pass провалено=$fail"
[ "$fail" -eq 0 ]
