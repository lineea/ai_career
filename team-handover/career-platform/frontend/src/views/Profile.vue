<template>
  <main class="page">
    <div class="page-head">
      <div>
        <h1>我的档案</h1>
        <div class="sub">技能与经历越完整，AI 生成的简历越有内容</div>
      </div>
    </div>

    <!-- 基本信息 -->
    <div class="card">
      <h2 class="card-title">基本信息</h2>
      <div class="row">
        <div class="field">
          <label>姓名</label>
          <input class="input" v-model.trim="me.name" />
        </div>
        <div class="field">
          <label>专业</label>
          <input class="input" v-model.trim="me.major" placeholder="如：人工智能" />
        </div>
        <div class="field">
          <label>年级</label>
          <select class="select" v-model.number="me.grade">
            <option :value="null">未选择</option>
            <option v-for="g in [1, 2, 3, 4]" :key="g" :value="g">{{ g }} 年级</option>
          </select>
        </div>
      </div>
      <div style="display: flex; gap: 10px; align-items: center">
        <button class="btn btn--sm" @click="saveMe" :disabled="savingMe">{{ savingMe ? '保存中…' : '保存基本信息' }}</button>
        <span v-if="meMsg" class="small" style="color: var(--accent2)">{{ meMsg }}</span>
      </div>
    </div>

    <!-- 技能自评 -->
    <div class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title" style="margin: 0">技能自评</h2>
          <div class="sub small muted">1 = 了解，3 = 能独立完成，5 = 能指导他人；点同一级可取消</div>
        </div>
        <button class="btn btn--primary btn--sm" @click="saveSkills" :disabled="savingSkills">
          {{ savingSkills ? '保存中…' : '保存技能' }}
        </button>
      </div>

      <div v-if="skillMsg" class="alert alert--ok" style="margin-top: 10px">{{ skillMsg }}</div>
      <div v-if="skillError" class="alert alert--error" style="margin-top: 10px">{{ skillError }}</div>

      <div v-for="group in grouped" :key="group.category" class="skill-group">
        <div class="skill-group__title">{{ group.category }}</div>
        <div v-for="s in group.items" :key="s.id" class="skill-line">
          <span class="skill-line__name">{{ s.name }}</span>
          <span class="levels">
            <button
              v-for="n in 5"
              :key="n"
              class="level-btn"
              :class="{ on: (levels[s.id]?.level || 0) === n }"
              type="button"
              @click="setLevel(s.id, n)"
            >{{ n }}</button>
          </span>
          <input
            v-if="(levels[s.id]?.level || 0) > 0"
            class="input evidence-input"
            v-model.trim="levels[s.id].evidence"
            placeholder="一句话证据（可选），如：课程项目用过"
          />
        </div>
      </div>
    </div>

    <!-- 项目与实习经历 -->
    <div class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title" style="margin: 0">项目与实习经历</h2>
          <div class="sub small muted">简历里的每一段经历都来自这里</div>
        </div>
        <button class="btn btn--sm" @click="addExp">+ 添加经历</button>
      </div>

      <div v-if="expMsg" class="alert alert--ok" style="margin-top: 10px">{{ expMsg }}</div>
      <div v-if="expError" class="alert alert--error" style="margin-top: 10px">{{ expError }}</div>

      <div v-if="!exps.length" class="muted small" style="padding: 10px 0">还没有经历。点右上角「+ 添加经历」，把课程项目、竞赛、实习写进来。</div>

      <div v-for="(e, i) in exps" :key="e.key" class="exp-card">
        <div class="row">
          <div class="field">
            <label>类型</label>
            <select class="select" v-model="e.type">
              <option value="project">项目</option>
              <option value="internship">实习</option>
            </select>
          </div>
          <div class="field" style="flex: 2 1 220px">
            <label>名称 *</label>
            <input class="input" v-model.trim="e.title" placeholder="如：校园二手交易平台" />
          </div>
          <div class="field">
            <label>角色</label>
            <input class="input" v-model.trim="e.role" placeholder="如：后端负责人" />
          </div>
          <div class="field">
            <label>时间</label>
            <input class="input" v-model.trim="e.period" placeholder="如：2026-03 ~ 2026-06" />
          </div>
        </div>
        <div class="field">
          <label>做过什么（每行一条，简历里会用到）</label>
          <textarea class="textarea" style="min-height: 70px" v-model="e.bulletsText" placeholder="使用 FastAPI 与 MySQL 实现商品与订单接口&#10;负责数据库设计与接口联调"></textarea>
        </div>
        <div style="display: flex; gap: 8px">
          <button class="btn btn--sm btn--primary" @click="saveExp(e)" :disabled="e.saving">{{ e.saving ? '保存中…' : '保存' }}</button>
          <button class="btn btn--sm btn--danger" @click="removeExp(e, i)">删除</button>
        </div>
      </div>
    </div>
  </main>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { auth, setUser } from '../store'

const me = reactive({ name: '', major: '', grade: null })
const savingMe = ref(false)
const meMsg = ref('')

const allSkills = ref([])
const levels = reactive({})
const savingSkills = ref(false)
const skillMsg = ref('')
const skillError = ref('')

const exps = ref([])
const expMsg = ref('')
const expError = ref('')

let tmpKey = 0

const grouped = computed(() => {
  const map = new Map()
  for (const s of allSkills.value) {
    if (!map.has(s.category)) map.set(s.category, [])
    map.get(s.category).push(s)
  }
  return Array.from(map.entries()).map(([category, items]) => ({ category, items }))
})

function setLevel(skillId, n) {
  const cur = levels[skillId]
  if (cur && cur.level === n) {
    cur.level = 0
  } else {
    if (!levels[skillId]) levels[skillId] = { level: n, evidence: '' }
    else levels[skillId].level = n
  }
}

function toExp(e) {
  return {
    key: e.id ?? 'new-' + ++tmpKey,
    id: e.id,
    type: e.type || 'project',
    title: e.title || '',
    role: e.role || '',
    period: e.period || '',
    bulletsText: (e.bullets || []).join('\n'),
    saving: false,
  }
}

function bulletsOf(e) {
  return e.bulletsText.split('\n').map((s) => s.trim()).filter(Boolean)
}

async function saveMe() {
  savingMe.value = true
  meMsg.value = ''
  try {
    const user = await api('/me', { method: 'PATCH', body: { name: me.name || null, major: me.major || null, grade: me.grade ?? null } })
    setUser(user)
    meMsg.value = '已保存'
  } catch (e) {
    meMsg.value = e.message
  } finally {
    savingMe.value = false
  }
}

async function saveSkills() {
  skillError.value = ''
  skillMsg.value = ''
  savingSkills.value = true
  try {
    const items = Object.entries(levels)
      .filter(([, v]) => v.level > 0)
      .map(([id, v]) => ({ skill_id: Number(id), level: v.level, evidence: v.evidence || null }))
    const saved = await api('/me/skills', { method: 'PUT', body: items })
    skillMsg.value = `已保存 ${saved.length} 项技能`
  } catch (e) {
    skillError.value = e.message
  } finally {
    savingSkills.value = false
  }
}

function addExp() {
  exps.value.unshift(toExp({ type: 'project', title: '', bullets: [] }))
}

async function saveExp(e) {
  expError.value = ''
  expMsg.value = ''
  if (!e.title) {
    expError.value = '请填写经历名称'
    return
  }
  e.saving = true
  try {
    const payload = { type: e.type, title: e.title, role: e.role || null, period: e.period || null, bullets: bulletsOf(e) }
    const saved = e.id
      ? await api('/experiences/' + e.id, { method: 'PATCH', body: payload })
      : await api('/experiences', { method: 'POST', body: payload })
    Object.assign(e, { id: saved.id, key: saved.id, saving: false })
    expMsg.value = `已保存「${saved.title}」`
  } catch (err) {
    expError.value = err.message
    e.saving = false
  }
}

async function removeExp(e, i) {
  expError.value = ''
  expMsg.value = ''
  try {
    if (e.id) await api('/experiences/' + e.id, { method: 'DELETE' })
    exps.value.splice(i, 1)
    expMsg.value = '已删除'
  } catch (err) {
    expError.value = err.message
  }
}

onMounted(async () => {
  try {
    const [user, dict, mine, expList] = await Promise.all([
      api('/me'),
      api('/skills'),
      api('/me/skills'),
      api('/experiences'),
    ])
    Object.assign(me, { name: user.name || '', major: user.major || '', grade: user.grade ?? null })
    allSkills.value = dict
    for (const s of mine) levels[s.skill_id] = { level: s.level, evidence: s.evidence || '' }
    exps.value = expList.map(toExp)
  } catch (e) {
    expError.value = e.message
  }
})
</script>

<style scoped>
.card-title { font-size: 15px; margin: 0 0 10px; }
.card-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; flex-wrap: wrap; }
.skill-group { margin-top: 14px; }
.skill-group__title { font-size: 12.5px; color: var(--accent2); font-weight: 650; margin-bottom: 4px; }
.skill-line { display: flex; align-items: center; gap: 10px; padding: 4px 0; flex-wrap: wrap; }
.skill-line__name { width: 128px; font-size: 14px; flex-shrink: 0; }
.levels { display: inline-flex; gap: 3px; }
.level-btn { width: 28px; height: 28px; border: 1px solid var(--rule); background: #fff; border-radius: 3px; cursor: pointer; font-size: 12.5px; color: var(--muted); }
.level-btn.on { background: var(--accent2); border-color: var(--accent2); color: #fff; font-weight: 700; }
.evidence-input { flex: 1; min-width: 160px; padding: 4px 8px; font-size: 12.5px; }
.exp-card { border-top: 1px solid var(--rule); margin-top: 14px; padding-top: 14px; }
</style>
