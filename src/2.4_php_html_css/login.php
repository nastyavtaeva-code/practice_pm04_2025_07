<?php
/** Вход пользователя (сессионная авторизация). */
require_once __DIR__ . '/includes/common.php';
start_session();

if (current_user() !== null) {
    header('Location: index.php');
    exit;
}

$error = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    if (!csrf_check()) {
        $error = 'Сессия устарела, обновите страницу';
    } else {
        $login = trim((string)($_POST['login'] ?? ''));
        $password = (string)($_POST['password'] ?? '');
        if ($login === '' || $password === '') {
            $error = 'Заполните оба поля';
        } else {
            $stmt = db()->prepare('SELECT id, password_hash FROM users WHERE login = ?');
            $stmt->execute([$login]);
            $row = $stmt->fetch(PDO::FETCH_ASSOC);
            if ($row && password_verify($password, $row['password_hash'])) {
                session_regenerate_id(true);
                $_SESSION['user_id'] = $row['id'];
                $_SESSION['flash'] = 'Добро пожаловать, ' . $login . '!';
                header('Location: index.php');
                exit;
            }
            $error = 'Неверный логин или пароль';
        }
    }
}

$title = 'Вход';
require __DIR__ . '/includes/header.php';
?>
<section class="auth-card card">
  <h1>Вход в систему</h1>
  <?php if ($error): ?><div class="alert"><?= e($error) ?></div><?php endif; ?>
  <form method="post" autocomplete="off">
    <?= csrf_field() ?>
    <label>Логин
      <input name="login" required maxlength="50" value="<?= e($_POST['login'] ?? '') ?>" />
    </label>
    <label>Пароль
      <input name="password" type="password" required />
    </label>
    <button type="submit" class="btn">Войти</button>
  </form>
  <p class="hint">Нет учётной записи? <a href="register.php">Зарегистрируйтесь</a></p>
</section>
<?php require __DIR__ . '/includes/footer.php'; ?>
