<template>
  <main class="page">
    <div class="page-head">
      <div>
        <h1>岗位广场</h1>
        <div class="sub">共 {{ total }} 个在招岗位</div>
      </div>
      <router-link v-if="auth.user?.role !== 'teacher'" to="/jobs/new" class="btn btn--sm">+ 提交岗位需求</router-link>
    </div>

    <form class="searchbar" @submit.prevent="search">
      <input class="input" v-model.trim="q" placeholder="搜索岗位名称 / 公司 / 关键词" />
      <button class="btn btn--primary" type="submit">搜索</button>
    </form>

    <div v-if="error" class="alert alert--error">{{ error }}</div>
    <div v-if="loading" class="empty">加载中…</div>

    <template v-else>
      <div v-if="!items.length" class="empty">没有找到匹配的岗位</div>
      <router-link v-for="j in items" :key="j.id" :to="'/jobs/' + j.id" class="card card--link">
        <div class="job-title">{{ j.title }}</div>
        <div class="job-meta">
          <span v-if="j.company">{{ j.company }}</span>
          <span v-if="j.city">{{ j.city }}</span>
          <span v-if="j.salary"><b>{{ j.salary }}</b></span>
          <span v-if="j.duration">实习 {{ j.duration }}</span>
          <span v-if="j.start_date">到岗 {{ j.start_date }}</span>
        </div>
        <div class="job-snippet">{{ j.jd_text }}</div>
      </router-link>

      <div class="pager" v-if="total > size">
        <button class="btn btn--sm" :disabled="page <= 1" @click="go(page - 1)">上一页</button>
        <span>第 {{ page }} / {{ pages }} 页</span>
        <button class="btn btn--sm" :disabled="page >= pages" @click="go(page + 1)">下一页</button>
      </div>
    </template>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'
import { auth } from '../store'

const q = ref('')
const page = ref(1)
const size = 10
const total = ref(0)
const items = ref([])
const loading = ref(true)
const error = ref('')

const pages = computed(() => Math.max(1, Math.ceil(total.value / size)))

async function load() {
  loading.value = true
  error.value = ''
  try {
    const params = new URLSearchParams({ page: String(page.value), size: String(size) })
    if (q.value) params.set('q', q.value)
    const data = await api('/jobs?' + params.toString())
    items.value = data.items
    total.value = data.total
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function go(p) {
  page.value = p
  load()
  window.scrollTo({ top: 0 })
}

onMounted(load)
</script>
