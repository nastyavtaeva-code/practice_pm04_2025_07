<?php
/** Выход: уничтожаем сессию. */
require_once __DIR__ . '/includes/common.php';
start_session();
$_SESSION = [];
session_destroy();
header('Location: login.php');
exit;
