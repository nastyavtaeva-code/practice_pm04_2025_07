/**
 * 2.3. Клиентская часть (React) Task Tracker.
 * Общается с Flask-сервером через JSON API, токен хранится в localStorage.
 * Логика повторяет ТЗ: экран входа/регистрации, CRUD над задачами,
 * изоляция данных по токену.
 */
import { useEffect, useRef, useState } from 'react'

const API = '/api'
const STATUS_LABEL = { new: 'Новая', in_progress: 'В работе', done: 'Готово' }

async function api(method, path, body, token) {
  const headers = { 'Content-Type': 'application/json' }
  if (token) headers['Authorization'] = 'Bearer ' + token
  const res = await fetch(API + path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body)
  })
  let data = null
  try { data = await res.json() } catch (_) { /* пустое тело */ }
  return { status: res.status, data }
}

export default function App() {
  const [session, setSession] = useState(null)      // {username} или null
  const [tasks, setTasks] = useState([])
  const [authMode, setAuthMode] = useState('login')
  const [authForm, setAuthForm] = useState({ username: '', password: '' })
  const [authError, setAuthError] = useState('')
  const [form, setForm] = useState({ title: '', description: '', status: 'new' })
  const [taskError, setTaskError] = useState('')
  const [editId, setEditId] = useState(null)
  const [toast, setToast] = useState('')
  const toastTimer = useRef(null)

  const tokenRef = useRef(localStorage.getItem('token') || '')

  function showToast(msg) {
    setToast(msg)
    clearTimeout(toastTimer.current)
    toastTimer.current = setTimeout(() => setToast(''), 2500)
  }

  function saveSession(tok, name) {
    tokenRef.current = tok
    localStorage.setItem('token', tok)
    localStorage.setItem('username', name)
    setSession({ username: name })
  }

  function dropSession() {
    tokenRef.current = ''
    localStorage.removeItem('token')
    localStorage.removeItem('username')
    setSession(null)
    setTasks([])
  }

  async function loadTasks() {
    const { status, data } = await api('GET', '/tasks', undefined, tokenRef.current)
    if (status === 401) {
      dropSession()
      setAuthError('Сессия истекла — войдите снова')
      return
    }
    if (status === 200) setTasks(data)
  }

  // восстановление сессии по токену
  useEffect(() => {
    ;(async () => {
      const tok = localStorage.getItem('token')
      if (!tok) return
      const { status, data } = await api('GET', '/me', undefined, tok)
      if (status === 200) {
        tokenRef.current = tok
        setSession({ username: data.username })
      } else {
        localStorage.removeItem('token')
        localStorage.removeItem('username')
      }
    })()
  }, [])

  useEffect(() => {
    if (session) loadTasks()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [session])

  // ---------- Авторизация ----------

  async function submitAuth(e) {
    e.preventDefault()
    setAuthError('')
    const username = authForm.username.trim()
    const password = authForm.password
    if (username.length < 3) {
      setAuthError('Имя пользователя — минимум 3 символа')
      return
    }
    if (password.length < 6) {
      setAuthError('Пароль — минимум 6 символов')
      return
    }
    const { status, data } = await api('POST', `/${authMode}`, { username, password })
    if (status === 200 && data.token) {
      saveSession(data.token, data.username)
      setAuthForm({ username: '', password: '' })
      showToast('Вход выполнен')
    } else if (status === 201) {
      showToast('Регистрация успешна — войдите')
      setAuthMode('login')
      setAuthForm((f) => ({ ...f, password: '' }))
    } else {
      setAuthError((data && data.error) || 'Ошибка запроса')
    }
  }

  async function logout() {
    await api('POST', '/logout', undefined, tokenRef.current)
    dropSession()
    setEditId(null)
    setForm({ title: '', description: '', status: 'new' })
  }

  // ---------- Задачи ----------

  function startEdit(t) {
    setEditId(t.id)
    setForm({ title: t.title, description: t.description || '', status: t.status })
    setTaskError('')
  }

  function resetForm() {
    setEditId(null)
    setForm({ title: '', description: '', status: 'new' })
    setTaskError('')
  }

  async function submitTask(e) {
    e.preventDefault()
    setTaskError('')
    const payload = {
      title: form.title.trim(),
      description: form.description,
      status: form.status
    }
    if (!payload.title) {
      setTaskError('Название задачи обязательно')
      return
    }
    if (payload.title.length > 200) {
      setTaskError('Название — максимум 200 символов')
      return
    }
    const isEdit = editId !== null
    const { status, data } = isEdit
      ? await api('PUT', `/tasks/${editId}`, payload, tokenRef.current)
      : await api('POST', '/tasks', payload, tokenRef.current)

    if (status === 200 || status === 201) {
      showToast(isEdit ? 'Задача обновлена' : 'Задача создана')
      resetForm()
      loadTasks()
    } else if (status === 401) {
      dropSession()
      setAuthError('Сессия истекла — войдите снова')
    } else {
      setTaskError((data && data.error) || 'Ошибка сохранения')
    }
  }

  async function removeTask(t) {
    if (!window.confirm(`Удалить задачу «${t.title}»?`)) return
    const { status, data } = await api('DELETE', `/tasks/${t.id}`, undefined, tokenRef.current)
    if (status === 200) {
      showToast('Задача удалена')
      if (editId === t.id) resetForm()
      loadTasks()
    } else if (status === 401) {
      dropSession()
      setAuthError('Сессия истекла — войдите снова')
    } else {
      setTaskError((data && data.error) || 'Ошибка удаления')
    }
  }

  // ---------- Экраны ----------

  if (!session) {
    return (
      <div className="app">
        <header className="header">
          <h1>🎯 Task Tracker</h1>
          <p className="subtitle">Клиент-серверное приложение: Python (Flask) + React</p>
        </header>

        <section id="auth-view" className="card">
          <div className="tabs">
            <button
              id="tab-login"
              className={`tab${authMode === 'login' ? ' active' : ''}`}
              onClick={() => { setAuthMode('login'); setAuthError('') }}
              type="button"
            >Вход</button>
            <button
              id="tab-register"
              className={`tab${authMode === 'register' ? ' active' : ''}`}
              onClick={() => { setAuthMode('register'); setAuthError('') }}
              type="button"
            >Регистрация</button>
          </div>
          <form onSubmit={submitAuth}>
            <label>Имя пользователя
              <input
                id="auth-username"
                autoComplete="username"
                required
                minLength={3}
                value={authForm.username}
                onChange={(e) => setAuthForm((f) => ({ ...f, username: e.target.value }))}
              />
            </label>
            <label>Пароль
              <input
                id="auth-password"
                type="password"
                autoComplete="current-password"
                required
                minLength={6}
                value={authForm.password}
                onChange={(e) => setAuthForm((f) => ({ ...f, password: e.target.value }))}
              />
            </label>
            {authError && <div id="auth-error" className="error">{authError}</div>}
            <button type="submit" className="primary wide" id="auth-submit">
              {authMode === 'login' ? 'Войти' : 'Зарегистрироваться'}
            </button>
          </form>
          <p className="hint">API: POST /api/login · POST /api/register · токен в заголовке Authorization</p>
        </section>

        {toast && <div id="toast" className="toast">{toast}</div>}
      </div>
    )
  }

  return (
    <div className="app">
      <header className="header">
        <h1>🎯 Task Tracker</h1>
        <p className="subtitle">Клиент-серверное приложение: Python (Flask) + React</p>
      </header>

      <section id="tasks-view">
        <div className="card toolbar">
          <span id="hello" className="hello">Пользователь: {session.username}</span>
          <button id="logout" className="ghost" onClick={logout}>Выйти</button>
        </div>

        <form id="task-form" className="card" onSubmit={submitTask}>
          <h2 id="task-form-title">
            {editId !== null ? `Редактирование задачи #${editId}` : 'Новая задача'}
          </h2>
          <label>Название *
            <input
              id="task-title"
              required
              maxLength={200}
              placeholder="Что нужно сделать?"
              value={form.title}
              onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))}
            />
          </label>
          <label>Описание
            <textarea
              id="task-description"
              rows={2}
              placeholder="Детали задачи"
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
            />
          </label>
          <div className="row">
            <label>Статус
              <select
                id="task-status"
                value={form.status}
                onChange={(e) => setForm((f) => ({ ...f, status: e.target.value }))}
              >
                <option value="new">Новая</option>
                <option value="in_progress">В работе</option>
                <option value="done">Готово</option>
              </select>
            </label>
            <div className="row-btns">
              <button type="submit" className="primary">Сохранить</button>
              {editId !== null && (
                <button type="button" id="task-cancel" className="ghost" onClick={resetForm}>
                  Отмена
                </button>
              )}
            </div>
          </div>
          {taskError && <div id="task-error" className="error">{taskError}</div>}
        </form>

        <div className="card">
          <h2>Мои задачи (<span id="task-count">{tasks.length}</span>)</h2>
          <ul id="task-list" className="task-list">
            {tasks.map((t) => (
              <li key={t.id} className={`task ${t.status}`}>
                <div className="task-main">
                  <span className="task-title">{t.title}</span>
                  {t.description && <span className="task-desc">{t.description}</span>}
                  <span className="task-meta">
                    #{t.id} · {STATUS_LABEL[t.status] || t.status} · {t.created_at}
                  </span>
                </div>
                <div className="task-actions">
                  <button type="button" onClick={() => startEdit(t)}>Изменить</button>
                  <button type="button" className="danger" onClick={() => removeTask(t)}>
                    Удалить
                  </button>
                </div>
              </li>
            ))}
          </ul>
          {tasks.length === 0 && (
            <p id="empty-note" className="hint">Задач пока нет — создайте первую.</p>
          )}
        </div>
      </section>

      {toast && <div id="toast" className="toast">{toast}</div>}
    </div>
  )
}
