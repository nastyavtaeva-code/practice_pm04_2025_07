<?php
/**
 * 2.2. Информационная система «Менеджер задач» (backend на PHP).
 *
 * Реализован REST API для сущности «Задача»:
 *   GET    /api/tasks?search=&status=   – список (с поиском и фильтром)
 *   GET    /api/tasks/{id}              – одна задача
 *   POST   /api/tasks                   – создание
 *   PUT    /api/tasks/{id}              – обновление
 *   DELETE /api/tasks/{id}              – удаление
 *
 * Хранение — SQLite (PDO). Запуск: php -S localhost:8081 api.php
 */

const DB_FILE = __DIR__ . '/tasks.db';

function db(): PDO {
    static $pdo;
    if ($pdo === null) {
        $pdo = new PDO('sqlite:' . DB_FILE);
        $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
        $pdo->exec("CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'new',
            created_at TEXT DEFAULT (datetime('now'))
        )");
    }
    return $pdo;
}

function send(int $code, $data): void {
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode($data, JSON_UNESCAPED_UNICODE);
    exit;
}

// --- CORS: разрешаем запросы со страниц приложения (другой порт/origin) ---
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(204);
    exit;
}

function read_body(): array {
    $raw = file_get_contents('php://input');
    $data = json_decode($raw, true);
    if (!is_array($data)) {
        $data = [];
    }
    return $data;
}

function validate(array $t): ?string {
    if (empty(trim((string)($t['title'] ?? '')))) {
        return 'Поле title обязательно и не может быть пустым';
    }
    $status = $t['status'] ?? 'new';
    if (!in_array($status, ['new', 'in_progress', 'done'], true)) {
        return 'Недопустимое значение status';
    }
    return null;
}

$uri = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$method = $_SERVER['REQUEST_METHOD'];
$segments = array_values(array_filter(explode('/', $uri), 'strlen'));
// ожидаем вид: api/tasks[/id]
if (($segments[0] ?? '') !== 'api' || ($segments[1] ?? '') !== 'tasks') {
    send(404, ['error' => 'Not found']);
}
$id = isset($segments[2]) ? (int)$segments[2] : null;
$pdo = db();

switch ($method) {
    case 'GET':
        if ($id !== null) {
            $stmt = $pdo->prepare('SELECT * FROM tasks WHERE id = ?');
            $stmt->execute([$id]);
            $row = $stmt->fetch(PDO::FETCH_ASSOC);
            $row ? send(200, $row) : send(404, ['error' => 'Задача не найдена']);
        }
        $sql = 'SELECT * FROM tasks WHERE 1=1';
        $params = [];
        if (!empty($_GET['search'])) {
            $sql .= ' AND (title LIKE ? OR description LIKE ?)';
            $like = '%' . $_GET['search'] . '%';
            $params[] = $like; $params[] = $like;
        }
        if (!empty($_GET['status'])) {
            $sql .= ' AND status = ?';
            $params[] = $_GET['status'];
        }
        $sql .= ' ORDER BY id DESC';
        $stmt = $pdo->prepare($sql);
        $stmt->execute($params);
        send(200, $stmt->fetchAll(PDO::FETCH_ASSOC));

    case 'POST':
        $t = read_body();
        if ($err = validate($t)) {
            send(400, ['error' => $err]);
        }
        $stmt = $pdo->prepare('INSERT INTO tasks (title, description, status) VALUES (?, ?, ?)');
        $stmt->execute([trim($t['title']), $t['description'] ?? '', $t['status'] ?? 'new']);
        $newId = $pdo->lastInsertId();
        $stmt = $pdo->prepare('SELECT * FROM tasks WHERE id = ?');
        $stmt->execute([$newId]);
        send(201, $stmt->fetch(PDO::FETCH_ASSOC));

    case 'PUT':
        if ($id === null) { send(400, ['error' => 'Не указан id']); }
        $t = read_body();
        if ($err = validate($t)) {
            send(400, ['error' => $err]);
        }
        $stmt = $pdo->prepare('UPDATE tasks SET title=?, description=?, status=? WHERE id=?');
        $stmt->execute([trim($t['title']), $t['description'] ?? '', $t['status'] ?? 'new', $id]);
        $stmt = $pdo->prepare('SELECT * FROM tasks WHERE id = ?');
        $stmt->execute([$id]);
        $row = $stmt->fetch(PDO::FETCH_ASSOC);
        $row ? send(200, $row) : send(404, ['error' => 'Задача не найдена']);

    case 'DELETE':
        if ($id === null) { send(400, ['error' => 'Не указан id']); }
        $stmt = $pdo->prepare('DELETE FROM tasks WHERE id = ?');
        $stmt->execute([$id]);
        send(200, ['deleted' => (int)$id]);

    default:
        send(405, ['error' => 'Method not allowed']);
}
