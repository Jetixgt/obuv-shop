// Единая точка обращения к API: добавляет токен и приводит ошибки к одному виду
const SESSION_KEY = 'obuv-session'

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

export function loadSession() {
  try {
    return JSON.parse(sessionStorage.getItem(SESSION_KEY))
  } catch {
    return null
  }
}

export function saveSession(session) {
  if (session) sessionStorage.setItem(SESSION_KEY, JSON.stringify(session))
  else sessionStorage.removeItem(SESSION_KEY)
}

export async function api(path, { method = 'GET', body, params } = {}) {
  const query = new URLSearchParams(
    Object.entries(params ?? {}).filter(([, value]) => value !== '' && value != null),
  ).toString()
  const headers = {}
  const token = loadSession()?.token
  if (token) headers.Authorization = `Bearer ${token}`
  const isFile = body instanceof FormData
  if (body && !isFile) headers['Content-Type'] = 'application/json'

  let response
  try {
    response = await fetch(`/api${path}${query ? `?${query}` : ''}`, {
      method,
      headers,
      body: body && !isFile ? JSON.stringify(body) : body,
    })
  } catch {
    throw new ApiError(0, 'Нет связи с сервером. Проверьте подключение.')
  }
  if (response.status === 204) return null
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(response.status, data?.detail ?? 'Сервер не отвечает. Повторите попытку позже.')
  }
  return data
}
