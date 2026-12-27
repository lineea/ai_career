<template>
  <main class="page">
    <div class="page-head no-print">
      <div>
        <h1>简历工坊</h1>
        <div class="sub">选目标岗位 → AI 生成要点 → 编辑 → 打印成 A4 一页</div>
      </div>
    </div>

    <!-- 控制区 -->
    <div class="card no-print">
      <div class="row" style="align-items: flex-end">
        <div class="field" style="flex: 2 1 260px">
          <label>目标岗位</label>
          <select class="select" v-model="jobId" @change="onJobChange">
            <option v-for="j in jobs" :key="j.id" :value="j.id">{{ j.title }}<template v-if="j.company"> · {{ j.company }}</template></option>
          </select>
        </div>
        <div class="field" style="flex: 0 0 auto; display: flex; gap: 8px">
          <button class="btn btn--primary" @click="generate" :disabled="generating || !jobId">
            {{ generating ? '生成中…' : 'AI 生成简历要点' }}
          </button>
        </div>
      </div>

      <div v-if="error" class="alert alert--error">{{ error }}</div>
      <div v-if="msg" class="alert alert--ok">{{ msg }}</div>

      <div class="meta-line">
        <span class="badge" :class="pages <= 1 ? 'badge--open' : (pages <= 1.5 ? 'badge--warn' : 'badge--closed')">
          当前约 {{ pages }} 页
        </span>
        <span v-if="pages > 1" class="small muted">超过 1 页，可删减要点或点「自动精简」</span>
        <span v-else class="small muted">符合“不超过 A4 一页”的要求</span>
      </div>

      <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px">
        <button class="btn btn--sm" @click="autoTrim" :disabled="pages <= 1">自动精简到 1 页</button>
        <button class="btn btn--sm btn--primary" @click="save" :disabled="saving">{{ saving ? '保存中…' : '保存简历' }}</button>
        <button class="btn btn--sm" @click="print">打印 / 导出 PDF</button>
        <span v-if="savedAt" class="small muted" style="align-self: center">上次保存：{{ savedAt }}</span>
      </div>
    </div>

    <!-- 编辑区 -->
    <div class="card no-print">
      <h2 class="card-title">编辑内容</h2>

      <div class="field">
        <label>一句话简介</label>
        <textarea class="textarea" style="min-height: 60px" v-model="content.summary" placeholder="不超过 40 字，突出与目标岗位最相关的技能"></textarea>
      </div>

      <div v-if="content.skills.length" class="field">
        <label>技能（来自「我的档案」中等级最高的 8 项）</label>
        <div class="chips">
          <span v-for="s in content.skills" :key="s.name" class="chip">{{ s.name }}</span>
        </div>
      </div>

      <div v-for="(e, i) in content.experiences" :key="e.id || i" class="exp-edit">
        <div class="row">
          <div class="field" style="flex: 2 1 200px">
            <label>名称</label>
            <input class="input" v-model.trim="e.title" />
          </div>
          <div class="field">
            <label>角色</label>
            <input class="input" v-model.trim="e.role" />
          </div>
          <div class="field">
            <label>时间</label>
            <input class="input" v-model.trim="e.period" />
          </div>
        </div>
        <div class="field">
          <label>要点（每行一条，建议 1~2 条，每条 ≤ 32 字）</label>
          <textarea class="textarea" style="min-height: 70px" v-model="e.bulletsText"></textarea>
        </div>
      </div>
    </div>

    <!-- 预览区 -->
    <div class="preview-wrap">
      <div class="resume-sheet" ref="sheetRef">
        <div class="resume-body" ref="bodyRef">
          <div class="resume__head">
            <div class="resume__name">{{ me.name || '姓名' }}</div>
            <div class="resume__contact">
              <span v-if="me.major">{{ me.major }}</span>
              <span v-if="me.grade">{{ me.grade }} 年级</span>
              <span v-if="jobTitle">求职意向：{{ jobTitle }}</span>
            </div>
          </div>

          <div v-if="content.summary" class="resume__sec">
            <div class="resume__sec-title">个人简介</div>
            <div class="resume__text">{{ content.summary }}</div>
          </div>

          <div v-if="content.skills.length" class="resume__sec">
            <div class="resume__sec-title">专业技能</div>
            <div class="resume__tags">
              <span v-for="s in content.skills" :key="s.name">{{ s.name }}</span>
            </div>
          </div>

          <div v-if="content.experiences.length" class="resume__sec">
            <div class="resume__sec-title">{{ content.experiences[0]?.type === 'internship' ? '实习经历' : '项目经历' }}</div>
            <div v-for="(e, i) in content.experiences" :key="i" class="resume__item">
              <div class="resume__row">
                <span class="resume__left">{{ e.title }}</span>
                <span class="resume__right">{{ e.period }}</span>
              </div>
              <div v-if="e.role" class="resume__role">{{ e.role }}</div>
              <ul class="resume__bullets">
                <li v-for="(b, k) in bulletsOf(e)" :key="k">{{ b }}</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  </main>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { api } from '../api'

const jobs = ref([])
const jobId = ref(null)
const me = reactive({ name: '', major: '', grade: null, intro: '' })
const content = reactive({ summary: '', skills: [], experiences: [] })

const resumeId = ref(null)
const savedAt = ref('')
const generating = ref(false)
const saving = ref(false)
const error = ref('')
const msg = ref('')

const bodyRef = ref(null)
const pages = ref(1)

const A4_CONTENT_HEIGHT = 1033 // 1123 - 上下页边距 12mm*2（≈45px*2）

const jobTitle = computed(() => {
  const j = jobs.value.find((x) => x.id === jobId.value)
  return j ? j.title : ''
})

function bulletsOf(e) {
  return (e.bulletsText || '').split('\n').map((s) => s.trim()).filter(Boolean)
}

function measure() {
  const h = bodyRef.value ? bodyRef.value.scrollHeight : 0
  pages.value = Math.max(1, Math.ceil(h / A4_CONTENT_HEIGHT))
}

watch(content, () => nextTick(measure), { deep: true })

async function onJobChange() {
  resumeId.value = null
  savedAt.value = ''
  msg.value = ''
  error.value = ''
  await loadExistingOrReset()
}

async function loadExistingOrReset() {
  try {
    const list = await api('/resumes?job_id=' + jobId.value)
    if (list.length) {
      const r = list[0]
      resumeId.value = r.id
      savedAt.value = r.updated_at
      content.summary = r.content.summary || ''
      content.skills = r.content.skills || []
      content.experiences = (r.content.experiences || []).map((e) => ({ ...e, bulletsText: (e.bullets || []).join('\n') }))
      return
    }
  } catch (e) {
    /* 读取失败则按空白重置 */
  }
  await resetFromProfile()
}

async function resetFromProfile() {
  const [expList, mySkills] = await Promise.all([api('/experiences'), api('/me/skills')])
  const top = [...mySkills].sort((a, b) => b.level - a.level).slice(0, 8)
  content.summary = me.intro || ''
  content.skills = top.map((s) => ({ name: s.skill_name, level: s.level }))
  content.experiences = expList.map((e) => ({
    id: e.id,
    type: e.type,
    title: e.title,
    role: e.role || '',
    period: e.period || '',
    bulletsText: (e.bullets || []).join('\n'),
  }))
}

async function generate() {
  error.value = ''
  msg.value = ''
  generating.value = true
  try {
    const draft = await api('/ai/resume-draft', { method: 'POST', body: { job_id: jobId.value } })
    if (draft.summary) content.summary = draft.summary
    for (const exp of content.experiences) {
      const hit = draft.experiences.find((x) => String(x.ref_id) === String(exp.id))
      if (hit && hit.bullets.length) exp.bulletsText = hit.bullets.join('\n')
    }
    msg.value = '已生成要点，可直接修改后保存或打印'
    await nextTick()
    measure()
  } catch (e) {
    error.value = e.message
  } finally {
    generating.value = false
  }
}

async function autoTrim() {
  error.value = ''
  let guard = 0
  await nextTick()
  measure()
  while (pages.value > 1 && guard < 6) {
    // 找到要点最多的一段，删掉最后一条
    let target = null
    for (const e of content.experiences) {
      const lines = bulletsOf(e)
      if (lines.length > 1 && (!target || lines.length > bulletsOf(target).length)) target = e
    }
    if (!target) break
    const lines = bulletsOf(target)
    lines.pop()
    target.bulletsText = lines.join('\n')
    await nextTick()
    measure()
    guard++
  }
  msg.value = pages.value <= 1 ? '已精简到 1 页' : '仍超过 1 页，请手动删减'
}

function payload() {
  return {
    job_id: jobId.value,
    template: 'classic',
    content: {
      summary: content.summary,
      skills: content.skills,
      experiences: content.experiences.map((e) => ({
        id: e.id,
        type: e.type,
        title: e.title,
        role: e.role,
        period: e.period,
        bullets: bulletsOf(e),
      })),
    },
    page_count: pages.value,
  }
}

async function save() {
  error.value = ''
  msg.value = ''
  saving.value = true
  try {
    await nextTick()
    measure()
    const body = payload()
    const res = resumeId.value
      ? await api('/resumes/' + resumeId.value, { method: 'PUT', body })
      : await api('/resumes', { method: 'POST', body })
    resumeId.value = res.id
    savedAt.value = res.updated_at
    msg.value = '简历已保存'
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}

function print() {
  window.print()
}

onMounted(async () => {
  try {
    const [user, jobList] = await Promise.all([api('/me'), api('/jobs?size=50')])
    Object.assign(me, { name: user.name || '', major: user.major || '', grade: user.grade ?? null, intro: user.intro || '' })
    jobs.value = jobList.items
    jobId.value = user.target_job_id && jobList.items.some((j) => j.id === user.target_job_id)
      ? user.target_job_id
      : (jobList.items[0]?.id ?? null)
    if (jobId.value) await loadExistingOrReset()
    await nextTick()
    measure()
  } catch (e) {
    error.value = e.message
  }
})
</script>

<style scoped>
.card-title { font-size: 15px; margin: 0 0 10px; }
.meta-line { display: flex; gap: 10px; align-items: center; margin-top: 4px; flex-wrap: wrap; }
.badge--warn { background: rgba(184, 132, 47, .15); color: var(--warn); }
.chips { display: flex; flex-wrap: wrap; gap: 6px; }
.chip { font-size: 12.5px; padding: 2px 9px; border: 1px solid var(--rule); border-radius: 12px; background: var(--bg2); }
.exp-edit { border-top: 1px solid var(--rule); padding-top: 12px; margin-top: 10px; }

/* A4 预览：794×1123 px（96dpi），页边距 12mm(≈45px) / 14mm(≈53px) */
.preview-wrap { overflow-x: auto; padding-bottom: 8px; }
.resume-sheet {
  width: 794px;
  padding: 45px 53px;
  margin: 0 auto;
  background: #fff;
  border: 1px solid var(--rule);
  box-shadow: 0 2px 10px rgba(0, 0, 0, .05);
  color: #1b1a17;
  font-size: 10.5pt;
  line-height: 1.5;
  box-sizing: border-box;
}
.resume-body { width: 100%; }
.resume__head { border-bottom: 1px solid #c9c4ba; padding-bottom: 8px; margin-bottom: 10px; }
.resume__name { font-size: 20pt; font-weight: 700; letter-spacing: 1px; }
.resume__contact { font-size: 9.5pt; color: #55514b; margin-top: 4px; display: flex; gap: 14px; flex-wrap: wrap; }
.resume__sec { margin-bottom: 9px; }
.resume__sec-title { font-size: 11pt; font-weight: 700; color: #a33c26; margin-bottom: 4px; }
.resume__text { font-size: 10.5pt; }
.resume__tags span { display: inline-block; border: 1px solid #d8d3c8; border-radius: 2px; padding: 1px 7px; margin: 0 6px 4px 0; font-size: 9.5pt; }
.resume__item { margin-bottom: 6px; }
.resume__row { overflow: hidden; }
.resume__left { float: left; font-weight: 600; }
.resume__right { float: right; color: #6b6660; font-size: 9.5pt; }
.resume__role { font-size: 9.5pt; color: #55514b; margin-top: 1px; clear: both; }
.resume__bullets { margin: 3px 0 0 0; padding-left: 16px; }
.resume__bullets li { margin-bottom: 2px; }

@media print {
  .no-print { display: none !important; }
  .preview-wrap { overflow: visible; }
  .resume-sheet { width: auto; padding: 0; margin: 0; border: none; box-shadow: none; }
}
</style>
