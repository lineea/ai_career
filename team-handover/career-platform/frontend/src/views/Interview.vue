<template>
  <main class="page interview-page">
    <div class="page-head">
      <div>
        <h1>模拟面试</h1>
        <div class="sub" v-if="jobTitle">目标岗位：{{ jobTitle }}</div>
      </div>
      <div class="head-right">
        <span class="badge badge--open">第 {{ round }} / {{ MAX_TURNS }} 轮</span>
        <button class="btn btn--sm" @click="voiceOn = !voiceOn">{{ voiceOn ? '朗读：开' : '朗读：关' }}</button>
      </div>
    </div>

    <div v-if="error" class="alert alert--error">{{ error }}</div>
    <div v-if="!voiceSupported" class="alert voice-hint">
      当前浏览器不支持语音识别，已切换为打字作答（推荐使用 Chrome / Edge）。
    </div>

    <div v-if="starting" class="empty">正在连接面试官…</div>

    <template v-else>
      <div class="chat">
        <div v-for="(m, i) in messages" :key="i" class="bubble-row" :class="m.role">
          <div class="bubble">
            <div class="bubble__who">{{ m.role === 'interviewer' ? '面试官' : '我' }}</div>
            <div class="bubble__text">{{ m.text }}</div>
          </div>
        </div>
        <div v-if="sending" class="bubble-row interviewer">
          <div class="bubble bubble--typing">面试官正在思考…</div>
        </div>
      </div>

      <div v-if="finished" class="finish-box">
        <div class="finish-box__text">面试已结束，可以查看评分报告了。</div>
        <button class="btn btn--primary" @click="finish" :disabled="finishing">
          {{ finishing ? '生成报告中…' : '查看评分报告' }}
        </button>
      </div>

      <div v-else class="composer">
        <textarea
          class="textarea composer__input"
          v-model="answer"
          placeholder="输入你的回答（尽量具体，带例子）…"
          @keydown.enter.exact.prevent="send"
        ></textarea>
        <div class="composer__actions">
          <button
            v-if="voiceSupported"
            class="btn btn--sm"
            :class="{ 'btn--primary': listening }"
            @click="toggleListen"
            type="button"
          >{{ listening ? '停止录音' : '语音作答' }}</button>
          <button class="btn btn--primary" @click="send" :disabled="sending || !answer.trim()">
            {{ sending ? '发送中…' : '发送' }}
          </button>
          <button class="btn btn--sm btn--danger" @click="finish" :disabled="finishing || messages.length < 3">
            结束面试
          </button>
        </div>
      </div>
    </template>
  </main>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'

const MAX_TURNS = 8

const route = useRoute()
const router = useRouter()

const jobId = Number(route.params.jobId)
const jobTitle = ref('')
const interviewId = ref(null)
const messages = ref([])
const stage = ref('')
const finished = ref(false)
const starting = ref(true)
const sending = ref(false)
const finishing = ref(false)
const error = ref('')
const answer = ref('')

const voiceOn = ref(true)
const listening = ref(false)

const SR = typeof window !== 'undefined' ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null
const voiceSupported = computed(() => !!SR)
let recognition = null

const round = computed(() => Math.max(1, messages.value.filter((m) => m.role === 'candidate').length + 1))

function speak(text) {
  if (!voiceOn.value || !text) return
  if (typeof window === 'undefined' || !window.speechSynthesis) return
  try {
    window.speechSynthesis.cancel()
    const u = new SpeechSynthesisUtterance(text)
    u.lang = 'zh-CN'
    u.rate = 1.05
    window.speechSynthesis.speak(u)
  } catch (e) {
    /* 朗读失败不影响主流程 */
  }
}

function toggleListen() {
  if (!SR) return
  if (listening.value) {
    stopListen()
    return
  }
  try {
    recognition = new SR()
    recognition.lang = 'zh-CN'
    recognition.continuous = true
    recognition.interimResults = true
    recognition.onresult = (ev) => {
      let text = ''
      for (let i = 0; i < ev.results.length; i++) text += ev.results[i][0].transcript
      answer.value = text
    }
    recognition.onend = () => {
      listening.value = false
    }
    recognition.onerror = () => {
      listening.value = false
    }
    recognition.start()
    listening.value = true
  } catch (e) {
    listening.value = false
    error.value = '无法启动语音识别，请改用打字作答'
  }
}

function stopListen() {
  listening.value = false
  if (recognition) {
    try {
      recognition.stop()
    } catch (e) {
      /* ignore */
    }
    recognition = null
  }
}

async function send() {
  const text = answer.value.trim()
  if (!text || sending.value || finished.value) return
  error.value = ''
  stopListen()
  messages.value.push({ role: 'candidate', text })
  answer.value = ''
  sending.value = true
  try {
    const res = await api('/interview/turn', {
      method: 'POST',
      body: { interview_id: interviewId.value, answer: text },
    })
    if (res.question) {
      messages.value.push({ role: 'interviewer', text: res.question })
      speak(res.question)
    }
    stage.value = res.stage || stage.value
    if (res.finished || !res.question) finished.value = true
  } catch (e) {
    error.value = e.message
  } finally {
    sending.value = false
  }
}

async function finish() {
  if (finishing.value) return
  finishing.value = true
  error.value = ''
  stopListen()
  try {
    await api('/interview/finish', { method: 'POST', body: { interview_id: interviewId.value } })
    router.push('/report/' + interviewId.value)
  } catch (e) {
    error.value = e.message
    finishing.value = false
  }
}

onMounted(async () => {
  try {
    const [job, started] = await Promise.all([
      api('/jobs/' + jobId),
      api('/interview/start', { method: 'POST', body: { job_id: jobId, mode: 'voice' } }),
    ])
    jobTitle.value = job.title
    interviewId.value = started.interview_id
    stage.value = started.stage || ''
    messages.value.push({ role: 'interviewer', text: started.question })
    speak(started.question)
  } catch (e) {
    error.value = e.message
  } finally {
    starting.value = false
  }
})

onBeforeUnmount(() => {
  stopListen()
  try {
    window.speechSynthesis && window.speechSynthesis.cancel()
  } catch (e) {
    /* ignore */
  }
})
</script>

<style scoped>
.head-right { display: flex; align-items: center; gap: 8px; }
.voice-hint { background: var(--bg2); border: 1px solid var(--rule); color: var(--muted); }
.chat { display: flex; flex-direction: column; gap: 10px; margin-bottom: 14px; }
.bubble-row { display: flex; }
.bubble-row.interviewer { justify-content: flex-start; }
.bubble-row.candidate { justify-content: flex-end; }
.bubble {
  max-width: 86%;
  padding: 10px 13px;
  border-radius: 6px;
  background: #fff;
  border: 1px solid var(--rule);
  font-size: 14.5px;
  line-height: 1.7;
}
.bubble-row.candidate .bubble { background: var(--accent2); border-color: var(--accent2); color: #fff; }
.bubble__who { font-size: 11px; opacity: .7; margin-bottom: 2px; }
.bubble__text { white-space: pre-wrap; }
.bubble--typing { color: var(--muted); font-style: italic; }
.composer { background: #fff; border: 1px solid var(--rule); border-radius: var(--radius); padding: 12px; position: sticky; bottom: 0; }
.composer__input { min-height: 84px; border: none; padding: 0; }
.composer__input:focus { border: none; }
.composer__actions { display: flex; gap: 8px; justify-content: flex-end; margin-top: 8px; flex-wrap: wrap; }
.finish-box { background: #fff; border: 1px solid var(--rule); border-radius: var(--radius); padding: 18px; text-align: center; }
.finish-box__text { margin-bottom: 12px; }
@media (max-width: 600px) {
  .bubble { max-width: 94%; }
}
</style>
