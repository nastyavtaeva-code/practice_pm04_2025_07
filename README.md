# Учебная практика ПМ.04 «Основы программирования» (06.07–12.07.2025)

**Специальность:** 09.02.07 Информационные системы и программирование
**Обучающийся:** Арташина А. А., группа ОКИП-12209КЗНвр
**Сроки:** 06.07.2025 – 12.07.2025
**База практики:** Университет «Синергия» (лабораторные условия)

Практическая часть (п. 2.1–2.5): пять самостоятельных программных модулей —
аналитический модуль на Python (рекламные бюджеты и продажи), три
веб-приложения «Менеджер задач» и интерактивная форма обратной связи.
Все программы запущены и протестированы; таблицы и графики в отчёте
получены реальными расчётами.

## Структура проекта

```
.
├── src/
│   ├── 2.1_python_analysis/     # Анализ данных в Python (numpy/scipy/matplotlib)
│   │   ├── analysis.py          #   корреляция, МНК-регрессия, 5 графиков
│   │   ├── data/Advertising.csv #   реальный набор ISLR (200 наблюдений)
│   │   └── results/             #   графики + metrics.json (результаты запуска)
│   ├── 2.2_react_php/           # ИС «Менеджер задач»: React + PHP
│   │   ├── backend/api.php      #   REST API (GET/POST/PUT/DELETE), SQLite, CORS
│   │   └── frontend/            #   клиент на React + Vite (npm run build)
│   ├── 2.3_python_js/           # Клиент-серверное приложение: Flask + React
│   │   ├── server.py            #   JSON API, PBKDF2-хеши, токены, изоляция данных
│   │   ├── frontend/            #   клиент на React (Vite)
│   │   └── static/dist/         #   собранный клиент (отдаётся Flask)
│   ├── 2.4_php_html_css/        # Динамическое приложение: PHP + HTML + CSS
│   │   ├── index.php, login.php, register.php, task_form.php, delete.php
│   │   ├── includes/            #   общий модуль БД/сессий/CSRF, шаблоны
│   │   └── style.css
│   └── 2.5_react_html_css/      # Интерактивная форма: React → PHP
│       ├── submit.php           #   серверная валидация + SQLite
│       ├── router.php           #   роутер встроенного PHP-сервера
│       └── frontend/            #   React-форма с клиентской валидацией
├── tests/                       # автотесты (bash + curl): 81 проверка
├── assets/                      # рисунки для отчёта, скриншоты приложений
├── 02_report/                   # отчёт-презентация (.pptx + .pdf)
└── README.md
```

## Запуск

Требования: PHP ≥ 8.1 (pdo_sqlite, mbstring), Python ≥ 3.10, Node.js ≥ 18.

### 2.1 — анализ данных
```bash
cd src/2.1_python_analysis
pip install numpy scipy matplotlib
python3 analysis.py          # результаты в results/
```

### 2.2 — React + PHP
```bash
cd src/2.2_react_php/backend && php -S localhost:8081 api.php   # API
cd ../frontend && npm install && npm run dev                     # клиент (port 5173)
# либо npm run build && раздать dist статикой
```

### 2.3 — Flask + React
```bash
cd src/2.3_python_js/frontend && npm install && npm run build
cd .. && pip install flask
python3 server.py            # http://localhost:8082
```

### 2.4 — PHP + HTML + CSS
```bash
cd src/2.4_php_html_css
php -S localhost:8084        # http://localhost:8084
```

### 2.5 — React + PHP
```bash
cd src/2.5_react_html_css/frontend && npm install && npm run build
cd .. && php -S localhost:8085 router.php   # http://localhost:8085
```

## Тесты

Перед первым запуском соберите фронтенды (нужен Node.js ≥ 18):

```bash
cd src/2.2_react_php/frontend && npm install && npm run build
cd ../../2.3_python_js/frontend && npm install && npm run build
cd ../../2.5_react_html_css/frontend && npm install && npm run build
```

Затем запустите тесты:

```bash
bash tests/test_2_1_analysis.sh # 15 проверок: запуск + граничные входные файлы
bash tests/test_2_2_api.sh      # 12 проверок: CRUD, поиск, фильтр, границы
bash tests/test_2_3_api.sh      # 20 проверок: страница клиента, auth, токены, изоляция
bash tests/test_2_4_app.sh      # 19 проверок: CSRF, XSS, фильтры, id, редиректы
bash tests/test_2_5_submit.sh   # 15 проверок: валидация, методы, SQLite
```

Итого: **81 автотест** во всех пяти модулях. Тесты проверяют живое
поведение приложений: пустой ввод, неверные типы и статусы, несуществующие id,
дубликаты, чужие и отозванные токены, XSS-ввод, сообщение длиннее лимита.

## Технологии

| Модуль | Стек |
|--------|------|
| 2.1 | Python 3, numpy, scipy, matplotlib, csv |
| 2.2 | React 18, Vite, PHP 8, PDO/SQLite, CORS |
| 2.3 | Python 3, Flask, React (Vite), SQLite, токен-авторизация |
| 2.4 | PHP 8, HTML5, CSS3, сессии, CSRF, SQLite |
| 2.5 | React 18, PHP 8, двойная валидация, SQLite |

## Отчёт

Отчёт-презентация (29 слайдов) оформлен по приложению 1 методических
указаний, включает блок-схемы по ГОСТ 19.701-90; файлы отчёта (.pptx и .pdf)
лежат в `02_report/` — это актуальная версия, подготовленная в PowerPoint.

## Сведения об использовании ИИ

Согласно Положению МФПУ «Синергия» об использовании технологий
искусственного интеллекта в научно-исследовательской деятельности
декларирую: при подготовке текста и оформления отчётной презентации
применялся ИИ-ассистент (сервис Arena.ai) как вспомогательный инструмент
(структурирование и формулировка текста слайдов, оформление, подготовка
README и описаний тестов, отладка и отдельные фрагменты кода модулей).
Все числовые результаты — 81 автотест, метрики регрессии (R² = 0,897),
корреляции — получены реальными запусками и сверены
с `results/metrics.json`; набор данных — реальный датасет ISLR «Advertising».
Отдельные фрагменты кода с участием ИИ я проверила и могу объяснить.
За содержание и достоверность работы отвечаю я — Арташина А. А.
Подробности — на последнем слайде отчёта «Сведения об использовании ИИ».
