<template>
  <header class="topbar" v-if="showNav">
    <div class="topbar__inner">
      <router-link to="/" class="brand">AI 职业发展平台</router-link>
      <nav class="nav">
        <router-link v-if="isTeacher" to="/teacher/jobs">岗位管理</router-link>
        <router-link to="/jobs">岗位广场</router-link>
        <template v-if="!isTeacher">
          <router-link to="/profile">我的档案</router-link>
          <router-link to="/resume">简历工坊</router-link>
        </template>
      </nav>
      <div class="topbar__user">
        <span class="name">{{ auth.user?.name || auth.user?.email }}</span>
        <span class="role-tag">{{ roleLabel }}</span>
        <button class="btn btn--sm btn--ghost" @click="logout">退出</button>
      </div>
    </div>
  </header>
  <router-view />
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { auth, clearAuth } from './store'

const route = useRoute()
const router = useRouter()

const isTeacher = computed(() => auth.user?.role === 'teacher')
const roleLabel = computed(() => ({ teacher: '教师', student: '学生', alumni: '校友' }[auth.user?.role] || '学生'))
const showNav = computed(() => !route.meta.public && !!auth.user)

function logout() {
  clearAuth()
  router.push('/login')
}
</script>
