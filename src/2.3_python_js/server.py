#!/usr/bin/env python3
"""
2.3. Клиент-серверное приложение на Python (Flask) + React.

Клиент-серверное взаимодействие на уровне JSON API:
  POST   /api/register   – регистрация пользователя
  POST   /api/login      – вход, возвращает токен сессии
  GET    /api/me         – текущий пользователь (по токену)
  GET    /api/tasks      – список задач (только свои)
  POST   /api/tasks      – создание задачи
  PUT    /api/tasks/<id> – обновление задачи
  DELETE /api/tasks/<id> – удаление задачи

Хранение: SQLite (встроенный модуль sqlite3, без внешних зависимостей).
Клиент: React (frontend/, сборка Vite -> static/dist).
Запуск: python3 server.py   (http://localhost:8082)
"""

import hashlib
import json
import os
import secrets
import sqlite3
import time
from functools import wraps

from flask import Flask, g, jsonify, request, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "tracker.db")
STATIC_DIR = os.path.join(BASE_DIR, "static")
DIST_DIR = os.path.join(STATIC_DIR, "dist")   # сборка React-клиента

app = Flask(__name__, static_folder=STATIC_DIR, static_url_path="")

# Токены активных сессий: token -> (user_id, username, срок жизни)
TOKENS = {}
TOKEN_TTL = 24 * 3600  # 24 часа

ALLOWED_STATUS = ("new", "in_progress", "done")


# ---------- База данных ----------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'new',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """
    )
    db.commit()
    db.close()


def hash_password(password: str, salt: str = "") -> str:
    salt = salt or secrets.token_hex(8)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000)
    return f"{salt}${dk.hex()}"


def check_password(password: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$", 1)
    except ValueError:
        return False
    return secrets.compare_digest(hash_password(password, salt), stored)


# ---------- Авторизация ----------

def get_token():
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        return header[7:].strip()
    return request.args.get("token", "")


def current_user():
    token = get_token()
    entry = TOKENS.get(token)
    if not entry:
        return None
    user_id, username, expires = entry
    if expires < time.time():
        TOKENS.pop(token, None)
        return None
    return {"id": user_id, "username": username}


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if user is None:
            return jsonify({"error": "Требуется авторизация"}), 401
        g.user = user
        return fn(*args, **kwargs)

    return wrapper


def validate_task(data) -> str | None:
    title = str(data.get("title", "")).strip()
    if not title:
        return "Поле title обязательно и не может быть пустым"
    if len(title) > 200:
        return "Название задачи слишком длинное (максимум 200 символов)"
    if data.get("status", "new") not in ALLOWED_STATUS:
        return "Недопустимое значение status"
    return None


def task_to_dict(row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "status": row["status"],
        "created_at": row["created_at"],
    }


# ---------- Страница ----------

@app.get("/")
def index():
    """Главная страница: собраный React-клиент (frontend/ -> static/dist)."""
    if not os.path.exists(os.path.join(DIST_DIR, "index.html")):
        return ("Клиент не собран. Выполните:\n"
                "cd frontend && npm install && npm run build"), 503
    return send_from_directory(DIST_DIR, "index.html")


# ---------- API ----------

@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    if not username or len(username) < 3:
        return jsonify({"error": "Имя пользователя — минимум 3 символа"}), 400
    if len(password) < 6:
        return jsonify({"error": "Пароль — минимум 6 символов"}), 400
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, hash_password(password)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "Пользователь с таким именем уже существует"}), 409
    return jsonify({"id": cur.lastrowid, "username": username}), 201


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    if not username or not password:
        return jsonify({"error": "Укажите имя пользователя и пароль"}), 400
    db = get_db()
    row = db.execute(
        "SELECT id, username, password_hash FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    if row is None or not check_password(password, row["password_hash"]):
        return jsonify({"error": "Неверное имя пользователя или пароль"}), 401
    token = secrets.token_hex(24)
    TOKENS[token] = (row["id"], row["username"], time.time() + TOKEN_TTL)
    return jsonify({"token": token, "username": row["username"]}), 200


@app.get("/api/me")
@login_required
def me():
    return jsonify(g.user), 200


@app.post("/api/logout")
def logout():
    token = get_token()
    TOKENS.pop(token, None)
    return jsonify({"ok": True}), 200


@app.get("/api/tasks")
@login_required
def list_tasks():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC",
        (g.user["id"],),
    ).fetchall()
    return jsonify([task_to_dict(r) for r in rows]), 200


@app.post("/api/tasks")
@login_required
def create_task():
    data = request.get_json(silent=True) or {}
    if err := validate_task(data):
        return jsonify({"error": err}), 400
    db = get_db()
    cur = db.execute(
        "INSERT INTO tasks (user_id, title, description, status) VALUES (?, ?, ?, ?)",
        (g.user["id"], str(data["title"]).strip(),
         str(data.get("description", "")), data.get("status", "new")),
    )
    db.commit()
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(task_to_dict(row)), 201


def own_task(task_id: int):
    db = get_db()
    return db.execute(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, g.user["id"]),
    ).fetchone()


@app.put("/api/tasks/<int:task_id>")
@login_required
def update_task(task_id):
    data = request.get_json(silent=True) or {}
    if err := validate_task(data):
        return jsonify({"error": err}), 400
    if own_task(task_id) is None:
        return jsonify({"error": "Задача не найдена"}), 404
    db = get_db()
    db.execute(
        "UPDATE tasks SET title = ?, description = ?, status = ? WHERE id = ?",
        (str(data["title"]).strip(), str(data.get("description", "")),
         data.get("status", "new"), task_id),
    )
    db.commit()
    return jsonify(task_to_dict(own_task(task_id))), 200


@app.delete("/api/tasks/<int:task_id>")
@login_required
def delete_task(task_id):
    if own_task(task_id) is None:
        return jsonify({"error": "Задача не найдена"}), 404
    db = get_db()
    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    return jsonify({"deleted": task_id}), 200


@app.errorhandler(404)
def not_found(_e):
    return jsonify({"error": "Not found"}), 404


if __name__ == "__main__":
    init_db()
    print("Сервер запущен: http://localhost:8082  (Ctrl+C — остановить)")
    app.run(host="0.0.0.0", port=8082, debug=False)
