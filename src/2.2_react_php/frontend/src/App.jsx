import React, { useEffect, useState } from 'react'
import { fetchTasks, createTask, updateTask, deleteTask } from './api.js'

const STATUS_LABEL = {
  new: 'Новая',
  in_progress: 'В работе',
  done: 'Готово'
}

const EMPTY_FORM = { title: '', description: '', status: 'new' }

export default function App() {
  const [tasks, setTasks] = useState([])
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [form, setForm] = useState(EMPTY_FORM)
  const [editId, setEditId] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    const r = await fetchTasks(search.trim(), statusFilter)
    if (r.status === 200) setTasks(r.body)
    setLoading(false)
  }

  // Перезагрузка списка при изменении поиска/фильтра
  useEffect(() => {
    const timer = setTimeout(load, 250)
    return () => clearTimeout(timer)
  }, [search, statusFilter])

  const flash = (msg) => {
    setNotice(msg)
    setTimeout(() => setNotice(''), 2500)
  }

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    if (!form.title.trim()) {
      setError('Введите название задачи')
      return
    }
    if (editId) {
      const r = await updateTask(editId, form)
      if (r.status === 200) {
        flash('Задача обновлена')
        setEditId(null)
        setForm(EMPTY_FORM)
        load()
      } else {
        setError(r.body.error || 'Ошибка сохранения')
      }
    } else {
      const r = await createTask(form)
      if (r.status === 201) {
        flash('Задача создана')
        setForm(EMPTY_FORM)
        load()
      } else {
        setError(r.body.error || 'Ошибка сохранения')
      }
    }
  }

  const startEdit = (t) => {
    setEditId(t.id)
    setForm({ title: t.title, description: t.description || '', status: t.status })
    setError('')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const remove = async (t) => {
    if (!window.confirm(`Удалить задачу «${t.title}»?`)) return
    const r = await deleteTask(t.id)
    if (r.status === 200) {
      flash('Задача удалена')
      if (editId === t.id) {
        setEditId(null)
        setForm(EMPTY_FORM)
      }
      load()
    }
  }

  const counts = tasks.reduce(
    (acc, t) => ({ ...acc, [t.status]: (acc[t.status] || 0) + 1 }),
    {}
  )

  return (
    <div className="app">
      <header className="header">
        <h1>📋 Менеджер задач</h1>
        <p className="subtitle">React + PHP · информационная система (2.2)</p>
      </header>

      {notice && <div className="notice">{notice}</div>}

      <section className="card">
        <h2>{editId ? 'Редактирование задачи' : 'Новая задача'}</h2>
        <form onSubmit={submit}>
          <label>
            Название *
            <input
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="Например: подписать отчёт"
              maxLength={120}
            />
          </label>
          <label>
            Описание
            <textarea
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Подробности задачи"
              rows={3}
            />
          </label>
          <div className="row">
            <label>
              Статус
              <select
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value })}
              >
                <option value="new">Новая</option>
                <option value="in_progress">В работе</option>
                <option value="done">Готово</option>
              </select>
            </label>
            <div className="buttons">
              <button type="submit" className="primary">
                {editId ? 'Сохранить' : 'Создать'}
              </button>
              {editId && (
                <button
                  type="button"
                  onClick={() => {
                    setEditId(null)
                    setForm(EMPTY_FORM)
                    setError('')
                  }}
                >
                  Отмена
                </button>
              )}
            </div>
          </div>
          {error && <div className="error">{error}</div>}
        </form>
      </section>

      <section className="card">
        <div className="row toolbar">
          <label className="grow">
            🔎 Поиск
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="по названию и описанию"
            />
          </label>
          <label>
            Статус
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">Все</option>
              <option value="new">Новая</option>
              <option value="in_progress">В работе</option>
              <option value="done">Готово</option>
            </select>
          </label>
        </div>

        <div className="chips">
          <span className="chip">Всего: {tasks.length}</span>
          <span className="chip new">Новых: {counts.new || 0}</span>
          <span className="chip prog">В работе: {counts.in_progress || 0}</span>
          <span className="chip done">Готово: {counts.done || 0}</span>
        </div>

        {loading ? (
          <p className="muted">Загрузка…</p>
        ) : tasks.length === 0 ? (
          <p className="muted">Задачи не найдены. Добавьте первую задачу.</p>
        ) : (
          <ul className="task-list">
            {tasks.map((t) => (
              <li key={t.id} className={`task ${t.status}`}>
                <div className="task-main">
                  <span className="task-title">{t.title}</span>
                  {t.description && <span className="task-desc">{t.description}</span>}
                  <span className="task-meta">
                    #{t.id} · {STATUS_LABEL[t.status]} · {t.created_at}
                  </span>
                </div>
                <div className="task-actions">
                  <button onClick={() => startEdit(t)}>Изменить</button>
                  <button className="danger" onClick={() => remove(t)}>
                    Удалить
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
