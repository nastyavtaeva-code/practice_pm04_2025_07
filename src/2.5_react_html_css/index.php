<?php
/**
 * Отдаёт собранное React-приложение (frontend/dist).
 * При разработке используется `npm run dev` (Vite), здесь — рабочая сборка.
 */
$dist = __DIR__ . '/frontend/dist/index.html';
if (is_file($dist)) {
    readfile($dist);
} else {
    http_response_code(500);
    echo 'Сборка не найдена. Выполните: cd frontend && npm install && npm run build';
}
