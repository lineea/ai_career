<template>
  <main class="login-page">
    <div class="login-card">
      <h1 class="login-title">AI 职业发展平台</h1>
      <p class="login-sub">岗位解析 · 简历生成 · 模拟面试</p>

      <div class="tabs">
        <button :class="{ on: mode === 'login' }" @click="switchMode('login')">登录</button>
        <button :class="{ on: mode === 'register' }" @click="switchMode('register')">注册</button>
      </div>

      <div v-if="error" class="alert alert--error">{{ error }}</div>

      <form @submit.prevent="submit">
        <div class="field">
          <label>邮箱</label>
          <input class="input" v-model.trim="form.email" type="email" placeholder="name@example.com" required autocomplete="username" />
        </div>
        <div class="field">
          <label>密码</label>
          <input class="input" v-model="form.password" type="password" :placeholder="mode === 'register' ? '至少 6 位' : '输入密码'" required autocomplete="current-password" />
        </div>

        <template v-if="mode === 'register'">
          <div class="field">
            <label>姓名</label>
            <input class="input" v-model.trim="form.name" placeholder="怎么称呼你" />
          </div>
          <div class="field">
            <label>身份</label>
            <select class="select" v-model="form.role">
              <option value="student">在校学生</option>
              <option value="teacher">教师</option>
              <option value="alumni">已毕业校友</option>
            </select>
          </div>
        </template>

        <button class="btn btn--primary login-submit" type="submit" :disabled="loading">
          {{ loading ? '请稍候…' : (mode === 'login' ? '登录' : '注册并登录') }}
        </button>
      </form>

      <p class="login-hint muted small">
        演示账号：学生 student@demo.local / student123 · 教师 teacher@demo.local / teacher123
      </p>
    </div>
  </main>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import { setAuth } from '../store'

const route = useRoute()
const router = useRouter()

const mode = ref('login')
const loading = ref(false)
const error = ref('')
const form = reactive({ email: '', password: '', name: '', role: 'student' })

function switchMode(m) {
  mode.value = m
  error.value = ''
}

async function submit() {
  error.value = ''
  if (mode.value === 'register' && form.password.length < 6) {
    error.value = '密码至少 6 位'
    return
  }
  loading.value = true
  try {
    const body = mode.value === 'login'
      ? { email: form.email, password: form.password }
      : { email: form.email, password: form.password, name: form.name || undefined, role: form.role }
    const data = await api('/auth/' + mode.value, { method: 'POST', body })
    setAuth(data.access_token, data.user)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    router.push(redirect)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page { min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 24px 16px; }
.login-card { width: 100%; max-width: 400px; background: #fff; border: 1px solid var(--rule); border-radius: var(--radius); padding: 28px 24px 20px; }
.login-title { font-size: 22px; margin: 0 0 4px; }
.login-sub { color: var(--muted); font-size: 13px; margin: 0 0 20px; }
.login-submit { width: 100%; margin-top: 6px; }
.login-hint { margin: 16px 0 0; line-height: 1.6; }
</style>
