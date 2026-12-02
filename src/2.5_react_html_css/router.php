<?php
/**
 * Роутер для встроенного PHP-сервера (п. 2.5).
 * Запуск: php -S localhost:8085 router.php
 *
 *   /               -> собранное React-приложение (frontend/dist/index.html)
 *   /assets/*       -> файлы сборки (JS, CSS)
 *   /submit.php     -> API приёма формы
 *   остальное       -> 404 (JSON)
 */

$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);

if ($path === '/submit.php' || str_ends_with($path, 'submit.php')) {
    require __DIR__ . '/submit.php';
    return true;
}

$file = __DIR__ . '/frontend/dist' . $path;
if ($path !== '/' && is_file($file)) {
    // MIME-типы для встроенного сервера
    $ext = strtolower(pathinfo($file, PATHINFO_EXTENSION));
    $types = [
        'js' => 'application/javascript', 'css' => 'text/css',
        'html' => 'text/html; charset=utf-8', 'svg' => 'image/svg+xml',
        'png' => 'image/png', 'jpg' => 'image/jpeg', 'ico' => 'image/x-icon',
        'map' => 'application/json', 'woff2' => 'font/woff2',
    ];
    header('Content-Type: ' . ($types[$ext] ?? 'application/octet-stream'));
    readfile($file);
    return true;
}

if ($path === '/' || $path === '/index.php') {
    $index = __DIR__ . '/frontend/dist/index.html';
    if (is_file($index)) {
        header('Content-Type: text/html; charset=utf-8');
        readfile($index);
        return true;
    }
    http_response_code(500);
    header('Content-Type: text/plain; charset=utf-8');
    echo 'Сборка не найдена: cd frontend && npm install && npm run build';
    return true;
}

http_response_code(404);
header('Content-Type: application/json; charset=utf-8');
echo json_encode(['error' => 'Not found'], JSON_UNESCAPED_UNICODE);
return true;
