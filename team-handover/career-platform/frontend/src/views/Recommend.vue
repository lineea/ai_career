<template>
  <main class="page">
    <p class="small" style="margin-top: 0"><router-link to="/teacher/jobs">&larr; 返回岗位管理</router-link></p>

    <div class="page-head">
      <div>
        <h1>推荐学生</h1>
        <div class="sub" v-if="job">岗位：{{ job.title }}<template v-if="job.company"> · {{ job.company }}</template></div>
      </div>
      <div style="display: flex; gap: 8px; align-items: center">
        <button class="btn btn--sm" @click="toggleAll">{{ allChecked ? '取消全选' : '全选' }}</button>
        <button class="btn btn--primary btn--sm" @click="exportZip" :disabled="!selected.length || exporting">
          {{ exporting ? '导出中…' : `批量导出简历（${selected.length}）` }}
        </button>
      </div>
    </div>

    <div v-if="error" class="alert alert--error">{{ error }}</div>
    <div v-if="msg" class="alert alert--ok">{{ msg }}</div>

    <div v-if="exporting || task" class="card export-card">
      <div class="export-line">
        <span>导出进度：{{ task ? task.done : 0 }} / {{ task ? task.total : selected.length }}</span>
        <span v-if="task && task.status === 'done'">
          <button class="btn btn--sm btn--primary" @click="downloadZip">下载 ZIP</button>
        </span>
      </div>
      <div v-if="task && task.status === 'failed'" class="alert alert--error" style="margin: 8px 0 0">{{ task.message }}</div>
    </div>

    <div v-if="loading" class="empty">加载中…</div>
    <div v-else-if="!items.length" class="empty">还没有学生注册</div>

    <div v-for="(it, i) in items" :key="it.student_id" class="card stu-card">
      <div class="stu-row">
        <label class="stu-check">
          <input type="checkbox" :value="it.student_id" v-model="selected" />
        </label>
        <div class="stu-main">
          <div class="stu-head">
            <span class="stu-name">{{ i + 1 }}. {{ it.name }}</span>
            <span class="muted small">
              <template v-if="it.major">{{ it.major }}</template>
              <template v-if="it.grade"> · {{ it.grade }} 年级</template>
              · 已填 {{ it.skill_count }} 项技能
            </span>
          </div>
          <div class="muted small" style="margin-top: 4px">
            命中 {{ it.hit }} / {{ it.total }} 项技能 · 覆盖 {{ pct(it.breakdown.coverage) }} · 熟练度 {{ pct(it.breakdown.proficiency) }} · {{ it.time_note }}
          </div>
          <div v-if="it.gaps.length" class="gap-list" style="margin-top: 8px">
            <span v-for="g in it.gaps" :key="g.skill_id" class="gap-chip">
              {{ g.skill_name }}<em v-if="g.is_must">必备</em>
            </span>
          </div>
          <div v-else class="small" style="color: var(--accent2); margin-top: 6px">技能要求已全部覆盖</div>
        </div>
        <div class="stu-score">
          <div class="score-num">{{ it.score }}</div>
          <div class="muted small">匹配分</div>
        </div>
      </div>
    </div>
  </main>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api, download } from '../api'

const route = useRoute()
const jobId = Number(route.params.jobId)

const job = ref(null)
const items = ref([])
const selected = ref([])
const loading = ref(true)
const error = ref('')
const msg = ref('')

const exporting = ref(false)
const task = ref(null)
let timer = null

const allChecked = computed(() => items.value.length > 0 && selected.value.length === items.value.length)

function pct(v) {
  return Math.round((Number(v) || 0) * 100) + '%'
}

function toggleAll() {
  selected.value = allChecked.value ? [] : items.value.map((x) => x.student_id)
}

async function exportZip() {
  error.value = ''
  msg.value = ''
  exporting.value = true
  task.value = null
  try {
    const t = await api('/teacher/export', { method: 'POST', body: { job_id: jobId, student_ids: selected.value } })
    task.value = t
    poll(t.task_id)
  } catch (e) {
    error.value = e.message
    exporting.value = false
  }
}

function poll(taskId) {
  if (timer) clearInterval(timer)
  timer = setInterval(async () => {
    try {
      const t = await api('/teacher/export/' + taskId)
      task.value = t
      if (t.status === 'done') {
        clearInterval(timer)
        timer = null
        exporting.value = false
        msg.value = `导出完成，共 ${t.total} 份简历`
      } else if (t.status === 'failed') {
        clearInterval(timer)
        timer = null
        exporting.value = false
        error.value = t.message || '导出失败'
      }
    } catch (e) {
      clearInterval(timer)
      timer = null
      exporting.value = false
      error.value = e.message
    }
  }, 1500)
}

async function downloadZip() {
  if (!task.value) return
  error.value = ''
  try {
    await download(`/api/teacher/export/${task.value.task_id}/download`, `resumes_${task.value.task_id}.zip`)
  } catch (e) {
    error.value = e.message
  }
}

onMounted(async () => {
  try {
    const [j, rec] = await Promise.all([api('/jobs/' + jobId), api('/teacher/recommend/' + jobId)])
    job.value = j
    items.value = rec.items || []
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.stu-row { display: flex; align-items: flex-start; gap: 12px; }
.stu-check { padding-top: 2px; }
.stu-main { flex: 1; min-width: 0; }
.stu-head { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: baseline; }
.stu-name { font-size: 15px; font-weight: 650; }
.stu-score { text-align: center; flex-shrink: 0; }
.score-num { font-size: 26px; font-weight: 700; color: var(--accent); line-height: 1.1; }
.gap-list { display: flex; flex-wrap: wrap; gap: 6px; }
.gap-chip { font-size: 12px; padding: 2px 8px; border: 1px solid var(--rule); border-radius: 3px; background: var(--bg2); }
.gap-chip em { font-style: normal; color: var(--accent); font-weight: 600; margin-left: 2px; }
.export-card { border-color: var(--accent2); }
.export-line { display: flex; justify-content: space-between; align-items: center; gap: 10px; font-size: 14px; }
</style>
