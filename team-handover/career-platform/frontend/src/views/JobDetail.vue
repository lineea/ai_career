<template>
  <main class="page">
    <p class="small" style="margin-top: 0"><router-link to="/jobs">&larr; 返回岗位广场</router-link></p>

    <div v-if="error" class="alert alert--error">{{ error }}</div>
    <div v-if="loading" class="empty">加载中…</div>

    <template v-else-if="job">
      <div class="card">
        <div class="page-head" style="margin-bottom: 8px">
          <div>
            <h1 style="font-size: 20px">{{ job.title }}</h1>
            <div class="job-meta" style="margin-top: 6px">
              <span v-if="job.company">{{ job.company }}</span>
              <span v-if="job.city">{{ job.city }}</span>
              <span v-if="job.salary"><b>{{ job.salary }}</b></span>
            </div>
          </div>
          <span class="badge" :class="job.status === 'open' ? 'badge--open' : 'badge--closed'">
            {{ job.status === 'open' ? '在招' : '已下架' }}
          </span>
        </div>

        <dl class="kv">
          <dt>到岗时间</dt><dd>{{ job.start_date || '不限 / 面议' }}</dd>
          <dt>实习时长</dt><dd>{{ job.duration || '面议' }}</dd>
          <dt>招聘截止</dt><dd>{{ job.deadline || '未注明' }}</dd>
          <dt>发布时间</dt><dd>{{ job.created_at }}</dd>
        </dl>

        <div v-if="!isTeacher" style="margin-top: 14px; display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
          <button class="btn btn--primary btn--sm" @click="setTarget" :disabled="saving">
            {{ isTarget ? '已设为目标岗位' : '设为目标岗位' }}
          </button>
          <router-link v-if="job.status === 'open'" class="btn btn--sm" :to="'/interview/' + job.id">开始模拟面试</router-link>
          <router-link class="btn btn--sm" to="/resume">去写简历</router-link>
          <span v-if="msg" class="small" :style="{ color: isTarget ? 'var(--accent2)' : 'var(--accent)' }">{{ msg }}</span>
        </div>
      </div>

      <!-- 我的匹配度（学生端） -->
      <div v-if="!isTeacher && job.skills.length" class="card">
        <h2 style="font-size: 15px; margin: 0 0 10px">我的匹配度</h2>
        <div v-if="matchLoading" class="muted small">计算中…</div>
        <template v-else-if="match">
          <div class="match-head">
            <div class="match-score">{{ match.score }}<span>分</span></div>
            <div class="muted small match-detail">
              命中 {{ match.hit }} / {{ match.total }} 项技能<br />
              技能覆盖 {{ pct(match.breakdown.coverage) }} · 熟练度 {{ pct(match.breakdown.proficiency) }} · 条件 {{ pct(match.breakdown.condition) }}<br />
              {{ match.time_note }}
            </div>
          </div>
          <div v-if="match.gaps.length" style="margin-top: 12px">
            <div class="small muted" style="margin-bottom: 6px">还缺这些技能（按重要度）：</div>
            <div class="gap-list">
              <span v-for="g in match.gaps" :key="g.skill_id" class="gap-chip">
                {{ g.skill_name }}
                <em v-if="g.is_must">必备</em>
                <span class="muted">· {{ g.job_count }} 个岗位要求</span>
              </span>
            </div>
          </div>
          <div v-else class="small" style="color: var(--accent2); margin-top: 10px">技能要求已全部覆盖</div>
        </template>
      </div>

      <div class="card">
        <h2 style="font-size: 15px; margin: 0 0 10px">技能要求</h2>
        <div v-if="!job.skills.length" class="muted small">
          暂未解析技能要求（下一步接入 AI 解析后自动生成）
        </div>
        <ul v-else class="plain-list">
          <li v-for="s in job.skills" :key="s.skill_id" style="display: flex; justify-content: space-between; gap: 10px">
            <span>
              {{ s.skill_name }}
              <span class="muted small">· {{ s.category }}</span>
              <span v-if="s.evidence" class="muted small" style="display: block">「{{ s.evidence }}」</span>
            </span>
            <span style="white-space: nowrap">
              <span v-if="s.is_must" class="badge badge--must">必备</span>
              <span class="muted small">权重 {{ s.weight }}</span>
            </span>
          </li>
        </ul>
      </div>

      <div class="card">
        <h2 style="font-size: 15px; margin: 0 0 10px">岗位描述</h2>
        <div class="jd-text">{{ job.jd_text }}</div>
      </div>
    </template>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'
import { auth, setUser } from '../store'

const route = useRoute()
const job = ref(null)
const loading = ref(true)
const error = ref('')
const saving = ref(false)
const msg = ref('')

const match = ref(null)
const matchLoading = ref(false)

const isTeacher = computed(() => auth.user?.role === 'teacher')
const isTarget = computed(() => auth.user?.target_job_id === job.value?.id)

function pct(v) {
  return Math.round((Number(v) || 0) * 100) + '%'
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    job.value = await api('/jobs/' + route.params.id)
    if (!isTeacher.value && job.value.skills && job.value.skills.length) {
      matchLoading.value = true
      api('/match/' + job.value.id)
        .then((m) => {
          match.value = m
        })
        .catch(() => {
          match.value = null
        })
        .finally(() => {
          matchLoading.value = false
        })
    }
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

async function setTarget() {
  saving.value = true
  msg.value = ''
  try {
    const user = await api('/me', { method: 'PATCH', body: { target_job_id: job.value.id } })
    setUser(user)
    msg.value = '已设置，首页将围绕这个岗位展示你的差距'
  } catch (e) {
    msg.value = e.message
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.match-head { display: flex; align-items: center; gap: 18px; flex-wrap: wrap; }
.match-score { font-size: 36px; font-weight: 700; color: var(--accent); line-height: 1; }
.match-score span { font-size: 13px; font-weight: 500; margin-left: 2px; color: var(--muted); }
.match-detail { line-height: 1.8; }
.gap-list { display: flex; flex-wrap: wrap; gap: 6px; }
.gap-chip { font-size: 12.5px; padding: 3px 9px; border: 1px solid var(--rule); border-radius: 3px; background: var(--bg2); }
.gap-chip em { font-style: normal; color: var(--accent); font-weight: 600; margin-left: 2px; }
</style>
