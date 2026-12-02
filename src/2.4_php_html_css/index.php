<?php
/**
 * Главная страница: список задач с поиском и фильтрацией.
 * Данные выбираются из SQLite и выводятся в HTML на сервере.
 */
require_once __DIR__ . '/includes/common.php';
require_auth();

$user = current_user();

// ---- Параметры поиска и фильтра ----
$search = trim((string)($_GET['q'] ?? ''));
$status = (string)($_GET['status'] ?? '');
$priority = (string)($_GET['priority'] ?? '');
$sort = (string)($_GET['sort'] ?? 'created');

$allowedStatus = ['active', 'done', 'all'];
$allowedPriority = ['high', 'normal', 'low', 'all'];
if (!in_array($status, $allowedStatus, true)) { $status = 'all'; }
if (!in_array($priority, $allowedPriority, true)) { $priority = 'all'; }

$sortSql = match ($sort) {
    'title' => 'title COLLATE NOCASE ASC',
    'due'   => 'CASE WHEN due_date IS NULL THEN 1 ELSE 0 END, due_date ASC',
    default => 'id DESC'
};

// ---- Формирование запроса ----
$sql = 'SELECT * FROM tasks WHERE user_id = :uid';
$params = [':uid' => $user['id']];

if ($search !== '') {
    $sql .= ' AND (title LIKE :q OR description LIKE :q)';
    $params[':q'] = '%' . $search . '%';
}
if ($status !== 'all') {
    $sql .= ' AND status = :status';
    $params[':status'] = $status;
}
if ($priority !== 'all') {
    $sql .= ' AND priority = :priority';
    $params[':priority'] = $priority;
}
$sql .= ' ORDER BY ' . $sortSql;

$stmt = db()->prepare($sql);
$stmt->execute($params);
$tasks = $stmt->fetchAll(PDO::FETCH_ASSOC);

$PRIORITY_LABEL = ['high' => 'Высокий', 'normal' => 'Обычный', 'low' => 'Низкий'];
$STATUS_LABEL = ['active' => 'Активна', 'done' => 'Завершена'];

$title = 'Мои задачи';
require __DIR__ . '/includes/header.php';
?>
<section class="card toolbar">
  <form method="get" class="filters">
    <input name="q" placeholder="Поиск по названию и описанию" value="<?= e($search) ?>" />
    <select name="status">
      <option value="all" <?= $status === 'all' ? 'selected' : '' ?>>Все статусы</option>
      <option value="active" <?= $status === 'active' ? 'selected' : '' ?>>Активные</option>
      <option value="done" <?= $status === 'done' ? 'selected' : '' ?>>Завершённые</option>
    </select>
    <select name="priority">
      <option value="all" <?= $priority === 'all' ? 'selected' : '' ?>>Все приоритеты</option>
      <option value="high" <?= $priority === 'high' ? 'selected' : '' ?>>Высокий</option>
      <option value="normal" <?= $priority === 'normal' ? 'selected' : '' ?>>Обычный</option>
      <option value="low" <?= $priority === 'low' ? 'selected' : '' ?>>Низкий</option>
    </select>
    <select name="sort">
      <option value="created" <?= $sort === 'created' ? 'selected' : '' ?>>Сначала новые</option>
      <option value="title" <?= $sort === 'title' ? 'selected' : '' ?>>По названию</option>
      <option value="due" <?= $sort === 'due' ? 'selected' : '' ?>>По сроку</option>
    </select>
    <button class="btn" type="submit">Применить</button>
    <a class="btn-ghost" href="index.php">Сбросить</a>
  </form>
</section>

<section class="card">
  <div class="section-head">
    <h1>Задачи: <?= count($tasks) ?></h1>
    <a class="btn" href="task_form.php">+ Новая задача</a>
  </div>

  <?php if (!$tasks): ?>
    <p class="empty">Задачи не найдены. <?php if ($search !== '' || $status !== 'all' || $priority !== 'all'): ?>
      Попробуйте изменить <a href="index.php">параметры фильтра</a>.<?php endif; ?></p>
  <?php else: ?>
    <table class="tasks">
      <thead>
        <tr>
          <th>№</th><th>Название</th><th>Приоритет</th><th>Срок</th><th>Статус</th><th></th>
        </tr>
      </thead>
      <tbody>
      <?php foreach ($tasks as $t): ?>
        <tr class="row-<?= e($t['status']) ?>">
          <td class="num"><?= (int)$t['id'] ?></td>
          <td class="name">
            <a href="task_form.php?id=<?= (int)$t['id'] ?>"><?= e($t['title']) ?></a>
            <?php if ($t['description']): ?>
              <div class="desc"><?= e($t['description']) ?></div>
            <?php endif; ?>
          </td>
          <td><span class="badge prio-<?= e($t['priority']) ?>"><?= $PRIORITY_LABEL[$t['priority']] ?? e($t['priority']) ?></span></td>
          <td><?= $t['due_date'] ? e($t['due_date']) : '—' ?></td>
          <td><span class="badge st-<?= e($t['status']) ?>"><?= $STATUS_LABEL[$t['status']] ?? e($t['status']) ?></span></td>
          <td class="actions">
            <a class="mini" href="task_form.php?id=<?= (int)$t['id'] ?>">Изменить</a>
            <form method="post" action="delete.php" class="inline"
                  onsubmit="return confirm('Удалить задачу «<?= e(addslashes($t['title'])) ?>»?')">
              <?= csrf_field() ?>
              <input type="hidden" name="id" value="<?= (int)$t['id'] ?>" />
              <button class="mini danger" type="submit">Удалить</button>
            </form>
          </td>
        </tr>
      <?php endforeach; ?>
      </tbody>
    </table>
  <?php endif; ?>
</section>
<?php require __DIR__ . '/includes/footer.php'; ?>
