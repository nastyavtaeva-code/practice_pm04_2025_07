<?php
/** Удаление задачи (POST + CSRF, только свои задачи). */
require_once __DIR__ . '/includes/common.php';
require_auth();

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Location: index.php');
    exit;
}
if (!csrf_check()) {
    $_SESSION['flash'] = 'Сессия устарела — попробуйте ещё раз';
    header('Location: index.php');
    exit;
}

$user = current_user();
$id = (int)($_POST['id'] ?? 0);

$stmt = db()->prepare('DELETE FROM tasks WHERE id = ? AND user_id = ?');
$stmt->execute([$id, $user['id']]);
$_SESSION['flash'] = $stmt->rowCount() > 0
    ? "Задача №$id удалена"
    : 'Задача не найдена — возможно, уже удалена';

header('Location: index.php');
exit;
