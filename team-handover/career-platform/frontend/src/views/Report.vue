<template>
  <main class="page">
    <div class="page-head">
      <div>
        <h1>面试评分报告</h1>
        <div class="sub" v-if="report && report.finished_at">完成时间：{{ report.finished_at }}</div>
      </div>
      <div style="display: flex; gap: 8px">
        <router-link to="/jobs" class="btn btn--sm">返回岗位广场</router-link>
        <router-link to="/resume" class="btn btn--sm">去简历工坊</router-link>
      </div>
    </div>

    <div v-if="error" class="alert alert--error">{{ error }}</div>
    <div v-if="loading" class="empty">加载中…</div>

    <template v-else-if="report">
      <div class="card score-card">
        <div>
          <div class="score-num">{{ report.overall.toFixed(1) }}</div>
          <div class="muted small">综合得分（5 分制）</div>
        </div>
        <div class="score-note muted small">
          评分来自面试官对每一轮回答的即时评价，证据为你的原话片段，仅作练习参考。
        </div>
      </div>

      <div class="card">
        <h2 class="card-title">各维度表现</h2>
        <div v-for="d in report.dimensions" :key="d.name" class="dim">
          <div class="dim__head">
            <span class="dim__name">{{ d.name }}</span>
            <span class="dim__score">{{ d.score.toFixed(1) }}</span>
          </div>
          <div class="dim__bar"><div class="dim__fill" :style="{ width: (d.score / 5 * 100) + '%' }"></div></div>
          <ul v-if="d.evidence && d.evidence.length" class="dim__evidence">
            <li v-for="(e, i) in d.evidence" :key="i">「{{ e }}」</li>
          </ul>
        </div>
      </div>

      <div class="card">
        <h2 class="card-title">改进建议</h2>
        <ol class="suggestions">
          <li v-for="(s, i) in report.suggestions" :key="i">{{ s }}</li>
        </ol>
      </div>
    </template>
  </main>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'

const route = useRoute()
const report = ref(null)
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    report.value = await api('/interview/' + route.params.id + '/report')
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.card-title { font-size: 15px; margin: 0 0 10px; }
.score-card { display: flex; align-items: center; gap: 24px; flex-wrap: wrap; }
.score-num { font-size: 42px; font-weight: 700; color: var(--accent); line-height: 1.1; }
.score-note { flex: 1; min-width: 200px; }
.dim { margin-bottom: 14px; }
.dim:last-child { margin-bottom: 0; }
.dim__head { display: flex; justify-content: space-between; font-size: 14px; margin-bottom: 4px; }
.dim__name { font-weight: 600; }
.dim__score { font-family: "Cascadia Mono", Consolas, monospace; color: var(--accent2); font-weight: 700; }
.dim__bar { height: 8px; background: var(--bg2); border-radius: 4px; overflow: hidden; }
.dim__fill { height: 100%; background: var(--accent2); border-radius: 4px; }
.dim__evidence { margin: 6px 0 0 0; padding-left: 16px; font-size: 12.5px; color: var(--muted); }
.suggestions { margin: 0; padding-left: 20px; font-size: 14px; }
.suggestions li { margin-bottom: 8px; }
</style>
