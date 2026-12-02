<?php
/**
 * Форма создания/редактирования задачи (серверная валидация + CSRF).
 * Работает в двух режимах: GET ?id= — редактирование, без id — создание.
 */
require_once __DIR__ . '/includes/common.php';
require_auth();

$user = current_user();
$id = isset($_GET['id']) ? (int)$_GET['id'] : 0;
$task = null;
$errors = [];

if ($id > 0) {
    $stmt = db()->prepare('SELECT * FROM tasks WHERE id = ? AND user_id = ?');
    $stmt->execute([$id, $user['id']]);
    $task = $stmt->fetch(PDO::FETCH_ASSOC);
    if (!$task) {
        $_SESSION['flash'] = 'Задача не найдена';
        header('Location: index.php');
        exit;
    }
}

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    if (!csrf_check()) {
        $errors[] = 'Сессия устарела, обновите страницу';
    } else {
        $title = trim((string)($_POST['title'] ?? ''));
        $description = trim((string)($_POST['description'] ?? ''));
        $priority = (string)($_POST['priority'] ?? 'normal');
        $status = (string)($_POST['status'] ?? 'active');
        $due = trim((string)($_POST['due_date'] ?? '')) ?: null;

        // ---- Серверная валидация ----
        if ($title === '') {
            $errors[] = 'Название задачи обязательно';
        } elseif (mb_strlen($title) > 200) {
            $errors[] = 'Название — не длиннее 200 символов';
        }
        if (!in_array($priority, ['high', 'normal', 'low'], true)) {
            $errors[] = 'Недопустимый приоритет';
        }
        if (!in_array($status, ['active', 'done'], true)) {
            $errors[] = 'Недопустимый статус';
        }
        if ($due !== null && !preg_match('/^\d{4}-\d{2}-\d{2}$/', $due)) {
            $errors[] = 'Срок должен быть в формате ГГГГ-ММ-ДД';
        }

        if (!$errors) {
            if ($task) {
                $stmt = db()->prepare(
                    'UPDATE tasks SET title=?, description=?, priority=?, status=?, due_date=? WHERE id=? AND user_id=?'
                );
                $stmt->execute([$title, $description, $priority, $status, $due, $task['id'], $user['id']]);
                $_SESSION['flash'] = 'Задача обновлена';
            } else {
                $stmt = db()->prepare(
                    'INSERT INTO tasks (user_id, title, description, priority, status, due_date) VALUES (?, ?, ?, ?, ?, ?)'
                );
                $stmt->execute([$user['id'], $title, $description, $priority, $status, $due]);
                $_SESSION['flash'] = 'Задача создана';
            }
            header('Location: index.php');
            exit;
        }
        // при ошибках заполняем поля введёнными значениями
        $task = [
            'title' => $title, 'description' => $description,
            'priority' => $priority, 'status' => $status, 'due_date' => $due,
        ];
    }
}

$title_page = $task && isset($task['id']) ? 'Редактирование задачи' : 'Новая задача';
$title = $title_page;
require __DIR__ . '/includes/header.php';
?>
<section class="card form-card">
  <h1><?= e($title_page) ?><?php if (!empty($task['id'])): ?> №<?= (int)$task['id'] ?><?php endif; ?></h1>

  <?php foreach ($errors as $err): ?>
    <div class="alert"><?= e($err) ?></div>
  <?php endforeach; ?>

  <form method="post" autocomplete="off">
    <?= csrf_field() ?>
    <label>Название *
      <input name="title" required maxlength="200"
             value="<?= e($task['title'] ?? '') ?>" placeholder="Что нужно сделать?" />
    </label>
    <label>Описание
      <textarea name="description" rows="4"
                placeholder="Подробности задачи"><?= e($task['description'] ?? '') ?></textarea>
    </label>
    <div class="grid3">
      <label>Приоритет
        <select name="priority">
          <?php foreach (['high' => 'Высокий', 'normal' => 'Обычный', 'low' => 'Низкий'] as $v => $lbl): ?>
            <option value="<?= $v ?>" <?= ($task['priority'] ?? 'normal') === $v ? 'selected' : '' ?>><?= $lbl ?></option>
          <?php endforeach; ?>
        </select>
      </label>
      <label>Статус
        <select name="status">
          <?php foreach (['active' => 'Активна', 'done' => 'Завершена'] as $v => $lbl): ?>
            <option value="<?= $v ?>" <?= ($task['status'] ?? 'active') === $v ? 'selected' : '' ?>><?= $lbl ?></option>
          <?php endforeach; ?>
        </select>
      </label>
      <label>Срок выполнения
        <input type="date" name="due_date" value="<?= e($task['due_date'] ?? '') ?>" />
      </label>
    </div>
    <div class="form-actions">
      <button class="btn" type="submit"><?= $task && !empty($task['id']) ? 'Сохранить' : 'Создать задачу' ?></button>
      <a class="btn-ghost" href="index.php">Отмена</a>
    </div>
  </form>
</section>
<?php require __DIR__ . '/includes/footer.php'; ?>
