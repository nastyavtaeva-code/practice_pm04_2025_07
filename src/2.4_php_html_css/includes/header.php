<?php
/** Общая "шапка" страницы. Ожидает переменные: $title, $user (или вычисляет сама). */
require_once __DIR__ . '/common.php';
$user = $user ?? current_user();
$page_title = $title ?? 'Журнал задач';
?>
<!doctype html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title><?= e($page_title) ?> — Журнал задач (2.4)</title>
  <link rel="stylesheet" href="style.css" />
</head>
<body>
<header class="topbar">
  <div class="brand">📒 Журнал задач <span>PHP + HTML + CSS</span></div>
  <nav>
    <?php if ($user): ?>
      <span class="who"><?= e($user['login']) ?></span>
      <a href="index.php">Задачи</a>
      <a href="task_form.php">Добавить</a>
      <a href="logout.php" class="btn-ghost">Выйти</a>
    <?php else: ?>
      <a href="login.php">Вход</a>
      <a href="register.php" class="btn-ghost">Регистрация</a>
    <?php endif; ?>
  </nav>
</header>
<main class="container">
<?php if (!empty($_SESSION['flash'])): ?>
  <div class="flash"><?= e($_SESSION['flash']) ?></div>
  <?php unset($_SESSION['flash']); ?>
<?php endif; ?>
