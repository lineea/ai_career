<template>
  <main class="page">
    <p class="small" style="margin-top: 0"><router-link to="/jobs">&larr; 返回岗位广场</router-link></p>

    <div class="page-head">
      <div>
        <h1>提交岗位需求</h1>
        <div class="sub">在校生、校友都可以把看到的企业招聘信息录进来，教师会在后台补充技能解析</div>
      </div>
    </div>

    <div v-if="error" class="alert alert--error">{{ error }}</div>

    <form class="card" @submit.prevent="submit">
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
        <textarea class="textarea" v-model.trim="form.jd_text" required minlength="10" placeholder="把招聘页面上的岗位职责、任职要求粘贴进来"></textarea>
      </div>

      <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
        <button class="btn btn--primary" type="submit" :disabled="saving">{{ saving ? '提交中…' : '提交' }}</button>
        <router-link to="/jobs" class="btn">取消</router-link>
      </div>
    </form>
  </main>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'

const router = useRouter()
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

async function submit() {
  error.value = ''
  saving.value = true
  try {
    const payload = {}
    for (const k of Object.keys(form)) payload[k] = form[k] === '' ? null : form[k]
    await api('/jobs', { method: 'POST', body: payload })
    router.push('/jobs')
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}
</script>
