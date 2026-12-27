<template>
  <main class="page">
    <p class="small" style="margin-top: 0"><router-link to="/teacher/jobs">&larr; 返回岗位管理</router-link></p>

    <div class="page-head">
      <div>
        <h1>{{ isEdit ? '编辑岗位' : '新建岗位' }}</h1>
        <div class="sub">JD 正文越完整，AI 解析出的技能越准</div>
      </div>
    </div>

    <div v-if="error" class="alert alert--error">{{ error }}</div>
    <div v-if="loading" class="empty">加载中…</div>

    <form v-else class="card" @submit.prevent="submit">
      <div class="field">
        <label>岗位名称 *</label>
        <input class="input" v-model.trim="form.title" required maxlength="100" placeholder="如：后端开发实习生" />
      </div>

      <div class="row">
        <div class="field">
          <label>公司</label>
          <input class="input" v-model.trim="form.company" placeholder="如：星澜智能" />
        </div>
        <div class="field">
          <label>城市</label>
          <input class="input" v-model.trim="form.city" placeholder="如：上海" />
        </div>
        <div class="field">
          <label>薪资</label>
          <input class="input" v-model.trim="form.salary" placeholder="如：200-300元/天" />
        </div>
      </div>

      <div class="row">
        <div class="field">
          <label>到岗时间</label>
          <input class="input" v-model.trim="form.start_date" placeholder="如：2026-03 或 尽快" />
        </div>
        <div class="field">
          <label>实习时长</label>
          <input class="input" v-model.trim="form.duration" placeholder="如：3个月" />
        </div>
        <div class="field">
          <label>招聘截止</label>
          <input class="input" v-model.trim="form.deadline" placeholder="如：2026-02-28" />
        </div>
      </div>

      <div class="field">
        <label>岗位描述（JD 正文）*</label>
        <textarea class="textarea" v-model.trim="form.jd_text" required minlength="10" placeholder="岗位职责、任职要求、加分项…"></textarea>
      </div>

      <div style="display: flex; gap: 8px">
        <button class="btn btn--primary" type="submit" :disabled="saving">{{ saving ? '保存中…' : '保存' }}</button>
        <router-link to="/teacher/jobs" class="btn">取消</router-link>
      </div>
    </form>

    <!-- 技能要求：AI 解析 + 人工校正 -->
    <div v-if="isEdit && !loading" class="card" style="margin-top: 16px">
      <div class="page-head" style="margin-bottom: 10px">
        <div>
          <h2 style="font-size: 16px; margin: 0">技能要求</h2>
          <div class="sub">AI 从 JD 抽取 → 人工校正 → 保存后学生端可见</div>
        </div>
        <button class="btn btn--primary btn--sm" @click="runParse" :disabled="parsing">
          {{ parsing ? '解析中…' : 'AI 解析技能' }}
        </button>
      </div>

      <div v-if="skillError" class="alert alert--error">{{ skillError }}</div>
      <div v-if="skillMsg" class="alert alert--ok">{{ skillMsg }}</div>

      <div v-if="unmatched.length" class="unmatched">
        <div class="small muted" style="margin-bottom: 6px">未识别词（可从下方手动添加对应技能）：</div>
        <span v-for="u in unmatched" :key="u.name" class="badge unmatched__tag">{{ u.name }}</span>
      </div>

      <div v-if="!skills.length" class="muted small">还没有技能要求。点右上角「AI 解析技能」自动抽取。</div>

      <div v-for="(s, i) in skills" :key="s.skill_id" class="skill-row">
        <div class="skill-row__name">
          <b>{{ s.skill_name }}</b>
          <span class="muted small">· {{ s.category }}</span>
          <span v-if="s.match && s.match !== 'exact'" class="badge badge--soft">{{ matchLabel(s.match) }}</span>
        </div>
        <div class="skill-row__ctrl">
          <label class="small"><input type="checkbox" v-model="s.is_must" /> 必备</label>
          <label class="small">权重
            <input class="input weight-input" type="number" min="0" max="1" step="0.05" v-model.number="s.weight" />
          </label>
          <button class="btn btn--sm btn--danger" @click="skills.splice(i, 1)">删除</button>
        </div>
      </div>

      <div class="add-row">
        <select class="select" v-model="addId">
          <option :value="null">手动添加技能…</option>
          <option v-for="s in addableSkills" :key="s.id" :value="s.id">{{ s.name }}（{{ s.category }}）</option>
        </select>
        <button class="btn btn--sm" @click="addSkill" :disabled="!addId">添加</button>
      </div>

      <div style="margin-top: 14px; display: flex; gap: 10px; align-items: center; flex-wrap: wrap">
        <button class="btn btn--primary" @click="saveSkills" :disabled="savingSkills || !skills.length">
          {{ savingSkills ? '保存中…' : '保存技能要求' }}
        </button>
        <span class="muted small">保存后学生端岗位详情即可看到这些技能</span>
      </div>
    </div>
  </main>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'

const route = useRoute()
const router = useRouter()

const isEdit = computed(() => !!route.params.id)
const loading = ref(false)
const saving = ref(false)
const error = ref('')

const form = reactive({
  title: '',
  company: '',
  city: '',
  salary: '',
  start_date: '',
  duration: '',
  deadline: '',
  jd_text: '',
})

// ---- 技能校正 ----
const skills = ref([])
const unmatched = ref([])
const allSkills = ref([])
const addId = ref(null)
const parsing = ref(false)
const savingSkills = ref(false)
const skillMsg = ref('')
const skillError = ref('')

const addableSkills = computed(() => {
  const has = new Set(skills.value.map((s) => s.skill_id))
  return allSkills.value.filter((s) => !has.has(s.id))
})

function matchLabel(m) {
  if (m === 'contains') return '模糊命中'
  if (m === 'fuzzy') return '近似匹配'
  return ''
}

function toPayload() {
  const out = {}
  for (const k of Object.keys(form)) {
    const v = form[k]
    out[k] = v === '' ? null : v
  }
  return out
}

async function load() {
  if (!isEdit.value) return
  loading.value = true
  try {
    const [job, dict] = await Promise.all([api('/jobs/' + route.params.id), api('/skills')])
    for (const k of Object.keys(form)) form[k] = job[k] ?? ''
    skills.value = (job.skills || []).map((s) => ({ ...s }))
    allSkills.value = dict
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

async function submit() {
  error.value = ''
  saving.value = true
  try {
    const payload = toPayload()
    if (isEdit.value) {
      await api('/jobs/' + route.params.id, { method: 'PATCH', body: payload })
      router.push('/teacher/jobs')
    } else {
      const created = await api('/jobs', { method: 'POST', body: payload })
      // 新建后直接进入编辑页，方便接着做 AI 解析
      router.replace('/teacher/jobs/' + created.id + '/edit')
      await load()
    }
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}

async function runParse() {
  skillError.value = ''
  skillMsg.value = ''
  parsing.value = true
  try {
    const res = await api('/ai/jd-parse', { method: 'POST', body: { job_id: Number(route.params.id) } })
    skills.value = res.skills.map((s) => ({ ...s }))
    unmatched.value = res.unmatched || []
    skillMsg.value = `解析完成：对齐 ${res.skills.length} 个技能，未识别 ${res.unmatched.length} 个`
  } catch (e) {
    skillError.value = e.message
  } finally {
    parsing.value = false
  }
}

function addSkill() {
  const s = allSkills.value.find((x) => x.id === addId.value)
  if (!s) return
  skills.value.push({
    skill_id: s.id,
    skill_name: s.name,
    category: s.category,
    weight: 0.5,
    is_must: false,
    evidence: null,
    match: 'manual',
  })
  addId.value = null
}

async function saveSkills() {
  skillError.value = ''
  skillMsg.value = ''
  savingSkills.value = true
  try {
    const items = skills.value.map((s) => ({
      skill_id: s.skill_id,
      weight: Number.isFinite(Number(s.weight)) ? Number(s.weight) : 0.5,
      is_must: !!s.is_must,
      evidence: s.evidence || null,
    }))
    const saved = await api('/jobs/' + route.params.id + '/skills', { method: 'PUT', body: items })
    skills.value = saved.skills.map((s) => ({ ...s }))
    skillMsg.value = `已保存 ${saved.skills.length} 个技能要求`
  } catch (e) {
    skillError.value = e.message
  } finally {
    savingSkills.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.skill-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid var(--rule);
  flex-wrap: wrap;
}
.skill-row__ctrl { display: flex; align-items: center; gap: 12px; }
.weight-input { width: 68px; padding: 4px 6px; font-size: 13px; }
.badge--soft { background: var(--bg2); color: var(--muted); margin-left: 4px; }
.unmatched { background: var(--bg2); padding: 10px 12px; border-radius: var(--radius); margin-bottom: 10px; }
.unmatched__tag { background: #fff; border: 1px solid var(--rule); margin: 0 6px 6px 0; color: var(--muted); }
.add-row { display: flex; gap: 8px; margin-top: 12px; align-items: center; }
.add-row .select { flex: 1; max-width: 320px; }
</style>
