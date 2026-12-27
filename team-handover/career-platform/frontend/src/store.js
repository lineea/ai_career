import { reactive } from 'vue'

const TOKEN_KEY = 'career_token'
const USER_KEY = 'career_user'

function readUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}

export const auth = reactive({
  user: readUser(),
})

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setAuth(token, user) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
  auth.user = user
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
  auth.user = null
}

export function setUser(user) {
  localStorage.setItem(USER_KEY, JSON.stringify(user))
  auth.user = user
}
