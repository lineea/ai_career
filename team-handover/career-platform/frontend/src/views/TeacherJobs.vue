<template>
  <main class="page">
    <div class="page-head">
      <div>
        <h1>岗位管理</h1>
        <div class="sub">共 {{ total }} 个岗位（含已下架）</div>
      </div>
      <div style="display: flex; gap: 8px">
        <button class="btn btn--sm" @click="exportAudit" :disabled="auditBusy">{{ auditBusy ? '导出中…' : '导出使用记录 CSV' }}</button>
        <router-link to="/teacher/jobs/new" class="btn btn--primary">+ 新建岗位</router-link>
      </div>
    </div>

    <div v-if="error" class="alert alert--error">{{ error }}</div>
    <div v-if="msg" class="alert alert--ok">{{ msg }}</div>

    <div class="tabs" style="max-width: 320px">
      <button :class="{ on: filter === 'all' }" @click="setFilter('all')">全部</button>
      <button :class="{ on: filter === 'open' }" @click="setFilter('open')">在招</button>
      <button :class="{ on: filter === 'closed' }" @click="setFilter('closed')">已下架</button>
    </div>

    <div v-if="loading" class="empty">加载中…</div>
    <div v-else-if="!items.length" class="empty">还没有岗位，点右上角新建一个</div>

    <div v-for="j in items" :key="j.id" class="card">
      <div class="tj-row">
        <div style="min-width: 0; flex: 1 1 220px">
          <div class="job-title">
            {{ j.title }}
            <span class="badge" :class="j.status === 'open' ? 'badge--open' : 'badge--closed'" style="vertical-align: 2px">
              {{ j.status === 'open' ? '在招' : '已下架' }}
            </span>
          </div>
          <div class="job-meta">
            <span v-if="j.company">{{ j.company }}</span>
            <span v-if="j.city">{{ j.city }}</span>
            <span v-if="j.salary">{{ j.salary }}</span>
            <span v-if="j.duration">{{ j.duration }}</span>
            <span class="muted">#{{ j.id }} · {{ j.created_at }}</span>
          </div>
        </div>
        <div class="tj-actions">
          <router-link class="btn btn--sm" :to="'/teacher/recommend/' + j.id">推荐</router-link>
          <router-link class="btn btn--sm" :to="'/jobs/' + j.id">查看</router-link>
          <router-link class="btn btn--sm" :to="'/teacher/jobs/' + j.id + '/edit'">编辑</router-link>
          <button class="btn btn--sm" :class="{ 'btn--danger': j.status === 'open' }" @click="toggle(j)" :disabled="busyId === j.id">
            {{ j.status === 'open' ? '下架' : '上架' }}
          </button>
        </div>
      </div>
    </div>
  </main>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api, download } from '../api'

const filter = ref('all')
const items = ref([])
const total = ref(0)
const loading = ref(true)
const error = ref('')
const msg = ref('')
const busyId = ref(null)
const auditBusy = ref(false)

async function exportAudit() {
  auditBusy.value = true
  error.value = ''
  msg.value = ''
  try {
    await download('/api/audit-logs?limit=5000', 'audit_logs.csv')
    msg.value = '使用记录已导出（CSV）'
  } catch (e) {
    error.value = e.message
  } finally {
    auditBusy.value = false
  }
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const params = new URLSearchParams({ size: '50' })
    if (filter.value !== 'all') params.set('status', filter.value)
    const data = await api('/jobs?' + params.toString())
    items.value = data.items
    total.value = data.total
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

function setFilter(f) {
  filter.value = f
  load()
}

async function toggle(job) {
  busyId.value = job.id
  msg.value = ''
  error.value = ''
  try {
    const next = job.status === 'open' ? 'closed' : 'open'
    await api('/jobs/' + job.id, { method: 'PATCH', body: { status: next } })
    msg.value = `「${job.title}」已${next === 'open' ? '上架' : '下架'}`
    await load()
  } catch (e) {
    error.value = e.message
  } finally {
    busyId.value = null
  }
}

onMounted(load)
</script>

<style scoped>
.tj-row { display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; flex-wrap: wrap; }
.tj-actions { display: flex; gap: 6px; flex-shrink: 0; flex-wrap: wrap; }
@media (max-width: 600px) {
  .tj-actions { width: 100%; }
  .tj-actions .btn { flex: 1 1 auto; }
}
</style>
