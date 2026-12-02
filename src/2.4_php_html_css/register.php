<?php
/** Регистрация нового пользователя. */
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
        $password2 = (string)($_POST['password2'] ?? '');
        if (mb_strlen($login) < 3) {
            $error = 'Логин — минимум 3 символа';
        } elseif (mb_strlen($password) < 6) {
            $error = 'Пароль — минимум 6 символов';
        } elseif ($password !== $password2) {
            $error = 'Пароли не совпадают';
        } else {
            try {
                $stmt = db()->prepare('INSERT INTO users (login, password_hash) VALUES (?, ?)');
                $stmt->execute([$login, password_hash($password, PASSWORD_DEFAULT)]);
                $_SESSION['flash'] = 'Регистрация прошла успешно — войдите';
                header('Location: login.php');
                exit;
            } catch (PDOException $ex) {
                $error = 'Пользователь с таким логином уже существует';
            }
        }
    }
}

$title = 'Регистрация';
require __DIR__ . '/includes/header.php';
?>
<section class="auth-card card">
  <h1>Регистрация</h1>
  <?php if ($error): ?><div class="alert"><?= e($error) ?></div><?php endif; ?>
  <form method="post" autocomplete="off">
    <?= csrf_field() ?>
    <label>Логин
      <input name="login" required minlength="3" maxlength="50" value="<?= e($_POST['login'] ?? '') ?>" />
    </label>
    <label>Пароль (от 6 символов)
      <input name="password" type="password" required minlength="6" />
    </label>
    <label>Повторите пароль
      <input name="password2" type="password" required minlength="6" />
    </label>
    <button type="submit" class="btn">Создать аккаунт</button>
  </form>
  <p class="hint">Уже есть аккаунт? <a href="login.php">Войти</a></p>
</section>
<?php require __DIR__ . '/includes/footer.php'; ?>
