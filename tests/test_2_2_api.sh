#!/usr/bin/env bash
# Автотесты REST API задачи 2.2 (React + PHP): CRUD, поиск, фильтр,
# граничные случаи. Запуск: bash tests/test_2_2_api.sh
set -u
cd "$(dirname "$0")/../src/2.2_react_php/backend"
rm -f tasks.db
php -S localhost:8081 api.php >/tmp/t22.log 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null' EXIT
for i in $(seq 1 20); do curl -s -o /dev/null localhost:8081/api/tasks && break; sleep 0.3; done
B="http://localhost:8081"
pass=0; fail=0
chk() { # chk <ожидаемый HTTP> <описание> <curl-args...>
  local want="$1" desc="$2"; shift 2
  local code
  code=$(curl -s -o /tmp/t22_body -w "%{http_code}" "$@")
  if [ "$code" = "$want" ]; then pass=$((pass+1)); echo "  OK  [$code] $desc"
  else fail=$((fail+1)); echo "  FAIL[$code≠$want] $desc"; fi
}

chk 201 "POST: создание задачи" -X POST $B/api/tasks -H 'Content-Type: application/json' \
    -d '{"title":"Написать отчёт","description":"ПМ.04","status":"new"}'
chk 201 "POST: вторая задача" -X POST $B/api/tasks -H 'Content-Type: application/json' \
    -d '{"title":"Сдать практику","status":"in_progress"}'
chk 200 "GET: список задач" $B/api/tasks
chk 200 "GET: поиск ?search=отчёт" "$B/api/tasks?search=%D0%BE%D1%82%D1%87%D1%91%D1%82"
chk 200 "GET: фильтр ?status=in_progress" "$B/api/tasks?status=in_progress"
chk 400 "ГРАНИЦА: POST с пустым title" -X POST $B/api/tasks \
    -H 'Content-Type: application/json' -d '{"title":"   "}'
chk 400 "ГРАНИЦА: POST с недопустимым status" -X POST $B/api/tasks \
    -H 'Content-Type: application/json' -d '{"title":"X","status":"banned"}'
chk 200 "PUT: обновление задачи 1" -X PUT $B/api/tasks/1 \
    -H 'Content-Type: application/json' -d '{"title":"Написать отчёт (финал)","status":"done"}'
chk 404 "ГРАНИЦА: PUT несуществующего id 999" -X PUT $B/api/tasks/999 \
    -H 'Content-Type: application/json' -d '{"title":"X"}'
chk 200 "DELETE: удаление задачи 1" -X DELETE $B/api/tasks/1
chk 404 "ГРАНИЦА: GET удалённой задачи" $B/api/tasks/1
chk 400 "ГРАНИЦА: PUT без id" -X PUT $B/api/tasks \
    -H 'Content-Type: application/json' -d '{"title":"X"}'

echo "ИТОГ 2.2: пройдено=$pass провалено=$fail"
[ "$fail" -eq 0 ]
