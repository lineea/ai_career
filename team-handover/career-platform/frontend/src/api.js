import { getToken, clearAuth } from './store'

/**
 * 统一请求封装：自动带 JWT、统一错误处理
 * @param {string} path  形如 '/jobs'（会自动拼上 /api）
 * @param {{method?: string, body?: any}} options
 */
export async function api(path, { method = 'GET', body } = {}) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const token = getToken()
  if (token) headers['Authorization'] = 'Bearer ' + token

  let res
  try {
    res = await fetch('/api' + path, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new Error('网络异常，请检查网络后重试')
  }

  const text = await res.text()
  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = text
  }

  if (!res.ok) {
    if (res.status === 401) {
      clearAuth()
      if (location.hash !== '#/login') location.hash = '#/login'
    }
    let detail = data && data.detail
    if (Array.isArray(detail)) detail = detail.map((d) => d.msg || JSON.stringify(d)).join('；')
    throw new Error(detail || `请求失败（${res.status}）`)
  }
  return data
}

/**
 * 带 JWT 的文件下载：fetch 成 blob 再触发浏览器保存（普通 <a href> 带不上 Authorization 头）
 * @param {string} path 形如 '/api/teacher/export/xxx/download' 或 '/api/audit-logs'
 */
export async function download(path, filename) {
  const token = getToken()
  const res = await fetch(path, { headers: token ? { Authorization: 'Bearer ' + token } : {} })
  if (!res.ok) throw new Error('下载失败（' + res.status + '）')
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
