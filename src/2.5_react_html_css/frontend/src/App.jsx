import React, { useState } from 'react'

/**
 * 2.5. Интерактивная страница «Обратная связь».
 *
 * Вся проверка данных сначала выполняется на клиенте (React):
 * поля проверяются при изменении и при отправке, ошибки показываются
 * мгновенно, без обращения к серверу. После успешной проверки данные
 * отправляются POST-запросом на PHP-скрипт submit.php, который
 * повторно валидирует данные и сохраняет их в базу.
 */

const TOPICS = [
  { value: '', label: '— выберите тему —' },
  { value: 'practice', label: 'Вопрос по учебной практике' },
  { value: 'code', label: 'Вопрос по коду проекта' },
  { value: 'report', label: 'Вопрос по отчёту' },
  { value: 'other', label: 'Другое' }
]

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/
const MAX_MESSAGE = 500

/** Проверка одного поля. Возвращает текст ошибки или '' если всё хорошо. */
function validateField(name, value, agree) {
  switch (name) {
    case 'name':
      if (!value.trim()) return 'Введите ваше имя'
      if (value.trim().length < 2) return 'Имя — минимум 2 символа'
      if (value.length > 100) return 'Имя — не длиннее 100 символов'
      return ''
    case 'email':
      if (!value.trim()) return 'Введите e-mail'
      if (!EMAIL_RE.test(value.trim())) return 'Формат e-mail: user@example.com'
      return ''
    case 'topic':
      return value ? '' : 'Выберите тему обращения'
    case 'message':
      if (!value.trim()) return 'Введите текст сообщения'
      if (value.trim().length < 10) return 'Сообщение — минимум 10 символов'
      if (value.length > MAX_MESSAGE) return `Максимум ${MAX_MESSAGE} символов`
      return ''
    case 'agree':
      return agree ? '' : 'Необходимо согласие на обработку данных'
    default:
      return ''
  }
}

const INITIAL = { name: '', email: '', topic: '', message: '', agree: false }

export default function App() {
  const [form, setForm] = useState(INITIAL)
  const [errors, setErrors] = useState({})
  const [touched, setTouched] = useState({})
  const [sending, setSending] = useState(false)
  const [serverError, setServerError] = useState('')
  const [ticket, setTicket] = useState(null)

  // Проверка одного поля с запоминанием, что пользователь его уже трогал
  const touch = (name, nextForm = form) => {
    setTouched((t) => ({ ...t, [name]: true }))
    const err = validateField(name, nextForm[name], nextForm.agree)
    setErrors((e) => ({ ...e, [name]: err }))
    return err
  }

  const onChange = (e) => {
    const { name, value, type, checked } = e.target
    const next = { ...form, [name]: type === 'checkbox' ? checked : value }
    setForm(next)
    if (touched[name] || type === 'checkbox') {
      touch(name, next)
    }
    setServerError('')
  }

  const onBlur = (e) => touch(e.target.name)

  const validateAll = () => {
    const errs = {}
    for (const field of ['name', 'email', 'topic', 'message', 'agree']) {
      errs[field] = validateField(field, form[field], form.agree)
    }
    setErrors(errs)
    setTouched({ name: true, email: true, topic: true, message: true, agree: true })
    return !Object.values(errs).some(Boolean)
  }

  const onSubmit = async (e) => {
    e.preventDefault()
    setServerError('')
    if (!validateAll()) {
      setServerError('Исправьте ошибки в форме — данные ещё не отправлены')
      return
    }
    setSending(true)
    try {
      const res = await fetch('submit.php', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: form.name.trim(),
          email: form.email.trim(),
          topic: form.topic,
          message: form.message,
          agree: form.agree
        })
      })
      const data = await res.json().catch(() => null)
      if (res.ok && data && data.ok) {
        setTicket(data)   // номер обращения из БД
      } else {
        setServerError((data && data.error) || `Ошибка сервера (HTTP ${res.status})`)
      }
    } catch {
      setServerError('Не удалось связаться с сервером — проверьте, что PHP запущен')
    } finally {
      setSending(false)
    }
  }

  const reset = () => {
    setForm(INITIAL)
    setErrors({})
    setTouched({})
    setServerError('')
    setTicket(null)
  }

  // ---------- Экран успеха ----------
  if (ticket) {
    return (
      <div className="page">
        <div className="form-card success-card">
          <div className="check">✅</div>
          <h1>Обращение принято</h1>
          <p>
            Номер вашего обращения: <strong>№{ticket.id}</strong>
            <br />
            Тема: <em>{TOPICS.find((t) => t.value === ticket.topic)?.label || ticket.topic}</em>
          </p>
          <p className="muted">
            Мы ответим на <strong>{ticket.email}</strong> в рабочие дни.
          </p>
          <button className="btn" onClick={reset}>Отправить ещё одно</button>
        </div>
      </div>
    )
  }

  const remaining = MAX_MESSAGE - form.message.length

  return (
    <div className="page">
      <header className="hero">
        <h1>📨 Обратная связь</h1>
        <p>Интерактивная форма · React проверяет данные на клиенте, PHP сохраняет на сервере</p>
      </header>

      <form className="form-card" onSubmit={onSubmit} noValidate>
        <label>
          Ваше имя *
          <input
            name="name"
            value={form.name}
            onChange={onChange}
            onBlur={onBlur}
            placeholder="Иванова Анастасия"
            className={touched.name && errors.name ? 'invalid' : ''}
            disabled={sending}
          />
          {touched.name && errors.name && <span className="field-error">{errors.name}</span>}
        </label>

        <label>
          E-mail *
          <input
            name="email"
            type="email"
            value={form.email}
            onChange={onChange}
            onBlur={onBlur}
            placeholder="user@example.com"
            className={touched.email && errors.email ? 'invalid' : ''}
            disabled={sending}
          />
          {touched.email && errors.email && <span className="field-error">{errors.email}</span>}
        </label>

        <label>
          Тема обращения *
          <select
            name="topic"
            value={form.topic}
            onChange={onChange}
            onBlur={onBlur}
            className={touched.topic && errors.topic ? 'invalid' : ''}
            disabled={sending}
          >
            {TOPICS.map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
          {touched.topic && errors.topic && <span className="field-error">{errors.topic}</span>}
        </label>

        <label>
          Сообщение *
          <textarea
            name="message"
            rows={5}
            value={form.message}
            onChange={onChange}
            onBlur={onBlur}
            placeholder="Опишите вопрос подробно (минимум 10 символов)"
            className={touched.message && errors.message ? 'invalid' : ''}
            disabled={sending}
          />
          <span className={`counter ${remaining < 0 ? 'over' : remaining < 50 ? 'warn' : ''}`}>
            {remaining} симв. осталось
          </span>
          {touched.message && errors.message && <span className="field-error">{errors.message}</span>}
        </label>

        <label className="checkbox">
          <input
            name="agree"
            type="checkbox"
            checked={form.agree}
            onChange={onChange}
            disabled={sending}
          />
          <span>
            Согласен(а) на обработку персональных данных *
            {touched.agree && errors.agree && <span className="field-error">{errors.agree}</span>}
          </span>
        </label>

        {serverError && <div className="server-error">{serverError}</div>}

        <div className="actions">
          <button className="btn" type="submit" disabled={sending}>
            {sending ? 'Отправка…' : 'Отправить'}
          </button>
          <button className="btn-ghost" type="button" onClick={reset} disabled={sending}>
            Очистить
          </button>
        </div>

        <p className="muted note">
          Поля со звёздочкой обязательны. Проверка выполняется дважды:
          в браузере (мгновенно) и на сервере (надёжно).
        </p>
      </form>
    </div>
  )
}
