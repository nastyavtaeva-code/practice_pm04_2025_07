/**
 * Клиентский слой для REST API задач.
 * Приложение умеет работать в двух режимах:
 *  - с живым backend (если отвечает http://localhost:8081);
 *  - с локальным запоминающимся хранилищем (localStorage) —
 *    сборка проекта остаётся рабочей и без запущенного сервера.
 */

const REMOTE = 'http://localhost:8081'
const LS_KEY = 'task-manager-tasks'

function loadLocal() {
  try {
    return JSON.parse(localStorage.getItem(LS_KEY) || '[]')
  } catch {
    return []
  }
}

function saveLocal(tasks) {
  localStorage.setItem(LS_KEY, JSON.stringify(tasks))
}

function localSeq(tasks) {
  return tasks.reduce((m, t) => Math.max(m, Number(t.id) || 0), 0)
}

async function tryRemote(path, options) {
  try {
    const r = await fetch(REMOTE + path, options)
    if (!r.ok && r.status !== 404 && r.status !== 400) {
      throw new Error('HTTP ' + r.status)
    }
    return { ok: true, status: r.status, body: await r.json() }
  } catch (e) {
    return { ok: false, error: e }
  }
}

async function api(method, path, data) {
  const opts = { method, headers: { 'Content-Type': 'application/json' } }
  if (data !== undefined) opts.body = JSON.stringify(data)

  const remote = await tryRemote(path, opts)
  if (remote.ok) return remote

  // ---- Резервный режим: локальное хранилище ----
  let tasks = loadLocal()
  const url = path.replace('/api', '')
  const [, resource, id] = url.split('/')

  if (method === 'GET' && !id) {
    const params = new URLSearchParams(path.split('?')[1] || '')
    let list = tasks
    const search = params.get('search')
    if (search) {
      const q = search.toLowerCase()
      list = list.filter(t =>
        (t.title || '').toLowerCase().includes(q) ||
        (t.description || '').toLowerCase().includes(q)
      )
    }
    const status = params.get('status')
    if (status) list = list.filter(t => t.status === status)
    return { ok: true, status: 200, body: list, local: true }
  }
  if (method === 'GET' && id) {
    const found = tasks.find(t => String(t.id) === String(id))
    return found
      ? { ok: true, status: 200, body: found, local: true }
      : { ok: true, status: 404, body: { error: 'Задача не найдена' }, local: true }
  }
  if (method === 'POST') {
    if (!data.title || !data.title.trim()) {
      return { ok: true, status: 400, body: { error: 'Поле title обязательно и не может быть пустым' }, local: true }
    }
    const task = {
      id: localSeq(tasks) + 1,
      title: data.title.trim(),
      description: data.description || '',
      status: data.status || 'new',
      created_at: new Date().toISOString().replace('T', ' ').slice(0, 19)
    }
    tasks = [task, ...tasks]
    saveLocal(tasks)
    return { ok: true, status: 201, body: task, local: true }
  }
  if (method === 'PUT' && id) {
    const idx = tasks.findIndex(t => String(t.id) === String(id))
    if (idx === -1) return { ok: true, status: 404, body: { error: 'Задача не найдена' }, local: true }
    if (!data.title || !data.title.trim()) {
      return { ok: true, status: 400, body: { error: 'Поле title обязательно и не может быть пустым' }, local: true }
    }
    tasks[idx] = { ...tasks[idx], title: data.title.trim(), description: data.description || '', status: data.status || 'new' }
    saveLocal(tasks)
    return { ok: true, status: 200, body: tasks[idx], local: true }
  }
  if (method === 'DELETE' && id) {
    tasks = tasks.filter(t => String(t.id) !== String(id))
    saveLocal(tasks)
    return { ok: true, status: 200, body: { deleted: Number(id) }, local: true }
  }
  return { ok: true, status: 405, body: { error: 'Method not allowed' }, local: true }
}

export const fetchTasks = (search, status) => {
  const qs = new URLSearchParams()
  if (search) qs.set('search', search)
  if (status) qs.set('status', status)
  const suffix = qs.toString() ? '?' + qs.toString() : ''
  return api('GET', '/api/tasks' + suffix)
}
export const fetchTask = (id) => api('GET', '/api/tasks/' + id)
export const createTask = (data) => api('POST', '/api/tasks', data)
export const updateTask = (id, data) => api('PUT', '/api/tasks/' + id, data)
export const deleteTask = (id) => api('DELETE', '/api/tasks/' + id)
