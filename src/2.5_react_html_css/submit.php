<?php
/**
 * 2.5. Приём данных интерактивной формы (React) на сервере.
 *
 * Клиент (React) уже проверил данные, но сервер повторяет проверку —
 * это принцип «не доверяй клиенту». Записи сохраняются в SQLite,
 * возвращается JSON вида {"ok": true, "id": 12}.
 *
 * Запуск: php -S localhost:8085   (корень — папка проекта)
 */

const DB_FILE = __DIR__ . '/feedback.db';
const ALLOWED_TOPICS = ['practice', 'code', 'report', 'other'];
const MAX_MESSAGE = 500;

header('Content-Type: application/json; charset=utf-8');

function respond(int $code, array $data): void
{
    http_response_code($code);
    echo json_encode($data, JSON_UNESCAPED_UNICODE);
    exit;
}

function db(): PDO
{
    static $pdo = null;
    if ($pdo === null) {
        $pdo = new PDO('sqlite:' . DB_FILE);
        $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
        $pdo->exec("CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            topic TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )");
    }
    return $pdo;
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    respond(405, ['error' => 'Только POST-запросы']);
}

$raw = file_get_contents('php://input');
$data = json_decode($raw, true);
if (!is_array($data)) {
    respond(400, ['error' => 'Ожидался JSON в теле запроса']);
}

// ---------- Серверная валидация ----------
$errors = [];

$name = trim((string)($data['name'] ?? ''));
if ($name === '') {
    $errors['name'] = 'Введите ваше имя';
} elseif (mb_strlen($name) < 2) {
    $errors['name'] = 'Имя — минимум 2 символа';
} elseif (mb_strlen($name) > 100) {
    $errors['name'] = 'Имя — не длиннее 100 символов';
}

$email = trim((string)($data['email'] ?? ''));
if ($email === '' || !filter_var($email, FILTER_VALIDATE_EMAIL)) {
    $errors['email'] = 'Некорректный e-mail';
}

$topic = (string)($data['topic'] ?? '');
if (!in_array($topic, ALLOWED_TOPICS, true)) {
    $errors['topic'] = 'Недопустимая тема обращения';
}

$message = trim((string)($data['message'] ?? ''));
if ($message === '') {
    $errors['message'] = 'Введите текст сообщения';
} elseif (mb_strlen($message) < 10) {
    $errors['message'] = 'Сообщение — минимум 10 символов';
} elseif (mb_strlen($message) > MAX_MESSAGE) {
    $errors['message'] = 'Сообщение длиннее ' . MAX_MESSAGE . ' символов';
}

if (empty($data['agree'])) {
    $errors['agree'] = 'Необходимо согласие на обработку данных';
}

if ($errors) {
    respond(422, ['error' => 'Данные не прошли проверку на сервере', 'fields' => $errors]);
}

// ---------- Сохранение ----------
$stmt = db()->prepare(
    'INSERT INTO feedback (name, email, topic, message) VALUES (?, ?, ?, ?)'
);
$stmt->execute([$name, $email, $topic, $message]);

respond(200, [
    'ok' => true,
    'id' => (int)db()->lastInsertId(),
    'email' => $email,
    'topic' => $topic,
]);
