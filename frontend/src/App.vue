<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import {
  BookOpen,
  Bot,
  Database,
  ExternalLink,
  LoaderCircle,
  Play,
  RefreshCw,
  Search,
  Send,
  Sparkles,
  UserRound,
} from 'lucide-vue-next'

type Freshness = {
  status: 'fresh' | 'stale' | 'unknown'
  reason: string
  crawled_at?: string | null
  ttl_days?: number
  age_days?: number | null
  content_hash?: string
}

type Citation = {
  id: string
  score: number
  vector_score?: number
  bm25_score?: number
  rrf_score?: number
  rerank_score?: number
  cross_encoder_score?: number
  cross_encoder_rank?: number
  rerank_signals?: {
    title_hits?: number
    content_hits?: number
    terms?: string[]
  }
  title: string
  source_url: string
  source_site: string
  doc_type: string
  content: string
  metadata?: {
    section_title?: string
    section_path?: string
    chunk_type?: string
    [key: string]: unknown
  }
  freshness?: Freshness
}

type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  content: string
  citations?: Citation[]
  usedLlm?: boolean
}

type KnowledgeStats = {
  documents: number
  corpus_items: number
  chunks: number
  sources: Array<{
    title: string
    source_url: string
    doc_type: string
    content_length: number
  }>
}

type Procedure = {
  id: string
  name: string
  category: string
  description: string
}

type EvalResults = {
  total: number
  source_hit_rate: number
  keyword_hit_rate: number
  recall_at_k?: number
  mrr?: number
  items: Array<{
    question_id: string
    question: string
    source_hit: boolean
    keyword_hit: boolean
    recall_at_k?: boolean
    reciprocal_rank?: number
    matched_rank?: number
    matched_source: string
    top_sources?: string[]
  }>
}

type FreshnessResults = {
  checked_at: string
  total: number
  fresh: number
  stale: number
  unknown: number
  items: Array<{
    id: string
    title: string
    source_url: string
    doc_type: string
    freshness: Freshness
  }>
}

type AdminAction = 'crawl' | 'build-corpus' | 'index' | 'eval' | 'check-freshness' | 'refresh-sources'

const suggestedQuestions = [
  '本科新生入学报到需要注意什么？',
  '校外使用 VPN 访问校园网资源需要什么账号？',
  '学籍身份信息如何修改或变更？',
  '本科生学分制里学分分为哪些类别？',
  '一网通办门户如何绑定校园邮箱？',
]

const messages = ref<ChatMessage[]>([
  {
    id: crypto.randomUUID(),
    role: 'assistant',
    content: '我是西邮手册助手，可以基于官方资料回答新生报到、学籍、校园网、VPN、资源平台等问题，并返回引用来源、检索分数、章节路径和资料新鲜度。',
  },
])
const input = ref('')
const loading = ref(false)
const error = ref('')
const chatPanel = ref<HTMLElement | null>(null)
const stats = ref<KnowledgeStats | null>(null)
const procedures = ref<Procedure[]>([])
const evalResults = ref<EvalResults | null>(null)
const freshnessResults = ref<FreshnessResults | null>(null)
const activeView = ref<'chat' | 'admin'>('chat')
const adminRunning = ref<AdminAction | ''>('')
const adminOutput = ref('')

const latestCitations = computed(() => {
  const latest = [...messages.value].reverse().find((item) => item.role === 'assistant' && item.citations?.length)
  return latest?.citations ?? []
})

async function ask(question?: string) {
  const query = (question ?? input.value).trim()
  if (!query || loading.value) return

  error.value = ''
  input.value = ''
  messages.value.push({ id: crypto.randomUUID(), role: 'user', content: query })
  loading.value = true
  await scrollToBottom()

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, limit: 4 }),
    })
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const data = await response.json()
    messages.value.push({
      id: crypto.randomUUID(),
      role: 'assistant',
      content: data.answer,
      citations: data.citations,
      usedLlm: data.used_llm,
    })
  } catch (err) {
    error.value = err instanceof Error ? err.message : '请求失败'
    messages.value.push({
      id: crypto.randomUUID(),
      role: 'assistant',
      content: '请求后端失败，请确认 FastAPI 服务已在 http://127.0.0.1:8000 启动。',
    })
  } finally {
    loading.value = false
    await scrollToBottom()
  }
}

async function loadStats() {
  try {
    const response = await fetch('/api/knowledge/stats')
    if (response.ok) stats.value = await response.json()
  } catch {
    stats.value = null
  }
}

async function loadProcedures() {
  try {
    const response = await fetch('/api/procedures')
    if (response.ok) procedures.value = await response.json()
  } catch {
    procedures.value = []
  }
}

async function loadEvalResults() {
  try {
    const response = await fetch('/api/admin/eval-results')
    if (response.ok) evalResults.value = await response.json()
  } catch {
    evalResults.value = null
  }
}

async function loadFreshnessResults() {
  try {
    const response = await fetch('/api/admin/check-freshness', { method: 'POST' })
    if (response.ok) freshnessResults.value = await response.json()
  } catch {
    freshnessResults.value = null
  }
}

async function runAdminAction(action: AdminAction) {
  if (adminRunning.value) return
  adminRunning.value = action
  adminOutput.value = ''
  try {
    const response = await fetch(`/api/admin/${action}`, { method: 'POST' })
    const data = await response.json()
    if (action === 'check-freshness') {
      freshnessResults.value = data
      adminOutput.value = `Freshness checked: total=${data.total}, fresh=${data.fresh}, stale=${data.stale}, unknown=${data.unknown}`
    } else if (action === 'refresh-sources') {
      adminOutput.value = `${data.ok ? '刷新完成' : '刷新失败'}\n\n${JSON.stringify(data.results, null, 2)}`
      await loadFreshnessResults()
    } else {
      adminOutput.value = `${data.ok ? '执行成功' : '执行失败'}\n\n${data.stdout || ''}${data.stderr || ''}`
    }
    await loadStats()
    await loadEvalResults()
  } catch (err) {
    adminOutput.value = err instanceof Error ? err.message : '执行失败'
  } finally {
    adminRunning.value = ''
  }
}

async function askGuide(procedure: Procedure) {
  await ask(`我要办理${procedure.name}`)
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    ask()
  }
}

async function scrollToBottom() {
  await nextTick()
  if (chatPanel.value) chatPanel.value.scrollTop = chatPanel.value.scrollHeight
}

function freshnessLabel(freshness?: Freshness) {
  if (!freshness) return 'unknown'
  if (freshness.status === 'fresh') return `fresh · ${freshness.age_days ?? '-'}d / ${freshness.ttl_days ?? '-'}d`
  if (freshness.status === 'stale') return `stale · ${freshness.age_days ?? '-'}d / ${freshness.ttl_days ?? '-'}d`
  return `unknown · ${freshness.reason}`
}

function score(value?: number) {
  return typeof value === 'number' ? value.toFixed(3) : '-'
}

onMounted(() => {
  loadStats()
  loadProcedures()
  loadEvalResults()
  loadFreshnessResults()
})
</script>

<template>
  <main class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark"><BookOpen :size="22" /></div>
        <div>
          <h1>西邮手册</h1>
          <p>新生 RAG 问答与导办</p>
        </div>
      </div>

      <section class="side-section">
        <div class="section-title"><Sparkles :size="16" /> 推荐问题</div>
        <button v-for="question in suggestedQuestions" :key="question" class="question-button" type="button" @click="ask(question)">
          {{ question }}
        </button>
      </section>

      <section class="side-section">
        <div class="section-title"><Database :size="16" /> 知识库</div>
        <div class="stats-grid">
          <div><strong>{{ stats?.documents ?? '-' }}</strong><span>文档</span></div>
          <div><strong>{{ stats?.corpus_items ?? '-' }}</strong><span>语料</span></div>
          <div><strong>{{ stats?.chunks ?? '-' }}</strong><span>Chunks</span></div>
        </div>
      </section>

      <section class="side-section">
        <div class="section-title"><RefreshCw :size="16" /> Freshness Skill</div>
        <div class="freshness-mini">
          <span>Fresh {{ freshnessResults?.fresh ?? '-' }}</span>
          <span>Stale {{ freshnessResults?.stale ?? '-' }}</span>
          <span>Unknown {{ freshnessResults?.unknown ?? '-' }}</span>
        </div>
      </section>

      <section class="side-section">
        <div class="section-title"><BookOpen :size="16" /> 导办事项</div>
        <button v-for="procedure in procedures" :key="procedure.id" class="procedure-button" type="button" @click="askGuide(procedure)">
          <strong>{{ procedure.name }}</strong>
          <span>{{ procedure.category }}</span>
        </button>
      </section>
    </aside>

    <section class="chat-area">
      <header class="topbar">
        <div>
          <p class="eyebrow">AI 新生助手</p>
          <h2>{{ activeView === 'chat' ? '基于官方资料回答，并返回引用来源与检索链路' : '知识库管理、评测与 Freshness Skill' }}</h2>
        </div>
        <div class="view-switch">
          <button type="button" :class="{ active: activeView === 'chat' }" @click="activeView = 'chat'">问答</button>
          <button type="button" :class="{ active: activeView === 'admin' }" @click="activeView = 'admin'">知识库</button>
        </div>
      </header>

      <div v-if="activeView === 'chat'" ref="chatPanel" class="messages">
        <article v-for="message in messages" :key="message.id" class="message" :class="message.role">
          <div class="avatar">
            <Bot v-if="message.role === 'assistant'" :size="18" />
            <UserRound v-else :size="18" />
          </div>
          <div class="bubble">
            <div class="message-text">{{ message.content }}</div>
            <div v-if="message.role === 'assistant' && message.usedLlm !== undefined" class="message-meta">
              {{ message.usedLlm ? 'DeepSeek 已生成' : '检索兜底回答' }}
            </div>
          </div>
        </article>

        <article v-if="loading" class="message assistant">
          <div class="avatar"><LoaderCircle class="spin" :size="18" /></div>
          <div class="bubble muted">正在执行 Dense / BM25 / RRF / rerank 检索链路...</div>
        </article>
      </div>

      <section v-else class="admin-panel">
        <div class="admin-stats">
          <div><span>Documents</span><strong>{{ stats?.documents ?? '-' }}</strong></div>
          <div><span>Corpus</span><strong>{{ stats?.corpus_items ?? '-' }}</strong></div>
          <div><span>Chunks</span><strong>{{ stats?.chunks ?? '-' }}</strong></div>
          <div><span>Source Hit</span><strong>{{ evalResults ? `${(evalResults.source_hit_rate * 100).toFixed(0)}%` : '-' }}</strong></div>
          <div><span>Recall@K</span><strong>{{ evalResults?.recall_at_k !== undefined ? `${(evalResults.recall_at_k * 100).toFixed(0)}%` : '-' }}</strong></div>
          <div><span>MRR</span><strong>{{ evalResults?.mrr !== undefined ? evalResults.mrr.toFixed(3) : '-' }}</strong></div>
        </div>

        <div class="admin-actions">
          <button type="button" :disabled="!!adminRunning" @click="runAdminAction('check-freshness')">
            <RefreshCw :size="16" /> 检查新鲜度
          </button>
          <button type="button" :disabled="!!adminRunning" @click="runAdminAction('refresh-sources')">
            <Play :size="16" /> 手动刷新数据源
          </button>
          <button type="button" :disabled="!!adminRunning" @click="runAdminAction('crawl')">
            <Play :size="16" /> 重新采集
          </button>
          <button type="button" :disabled="!!adminRunning" @click="runAdminAction('build-corpus')">
            <Play :size="16" /> 构建语料
          </button>
          <button type="button" :disabled="!!adminRunning" @click="runAdminAction('index')">
            <Play :size="16" /> 向量入库
          </button>
          <button type="button" :disabled="!!adminRunning" @click="runAdminAction('eval')">
            <Play :size="16" /> 运行评测
          </button>
        </div>

        <section class="admin-section">
          <h3>评测结果</h3>
          <article v-for="item in evalResults?.items ?? []" :key="item.question_id" class="eval-row">
            <div>
              <strong>{{ item.question }}</strong>
              <span>Top1: {{ item.matched_source || '-' }}</span>
            </div>
            <div class="eval-tags">
              <span :class="{ ok: item.source_hit }">Top1</span>
              <span :class="{ ok: item.recall_at_k }">Recall@K</span>
              <span :class="{ ok: item.keyword_hit }">关键词</span>
              <span>RR {{ score(item.reciprocal_rank) }}</span>
            </div>
          </article>
        </section>

        <section class="admin-section">
          <h3>Freshness Skill 执行结果</h3>
          <article v-for="item in freshnessResults?.items ?? []" :key="item.id" class="admin-source">
            <div>
              <strong>{{ item.title }}</strong>
              <span>{{ item.doc_type }} · {{ freshnessLabel(item.freshness) }}</span>
            </div>
            <span class="freshness-badge" :class="item.freshness.status">{{ item.freshness.status }}</span>
          </article>
        </section>

        <pre v-if="adminOutput" class="admin-output">{{ adminOutput }}</pre>
      </section>

      <form v-if="activeView === 'chat'" class="composer" @submit.prevent="ask()">
        <textarea v-model="input" placeholder="输入新生报到、学籍、校园网、VPN、邮箱等问题" rows="2" @keydown="onKeydown"></textarea>
        <button class="send-button" type="submit" :disabled="loading || !input.trim()" title="发送">
          <Send :size="20" />
        </button>
      </form>
      <p v-if="activeView === 'chat' && error" class="error-text">{{ error }}</p>
    </section>

    <aside class="sources">
      <div class="sources-header">
        <div>
          <p class="eyebrow">Retrieval Pipeline</p>
          <h2>引用来源</h2>
        </div>
        <Search :size="20" />
      </div>

      <div class="pipeline-line">
        Dense -> BM25 -> Keyword -> RRF -> Lightweight Rerank -> Cross-Encoder
      </div>

      <div v-if="latestCitations.length" class="source-list">
        <article v-for="citation in latestCitations" :key="citation.id" class="source-item">
          <div class="source-topline">
            <span>{{ citation.doc_type.toUpperCase() }}</span>
            <strong>{{ score(citation.score) }}</strong>
          </div>
          <span class="freshness-badge" :class="citation.freshness?.status ?? 'unknown'">
            {{ freshnessLabel(citation.freshness) }}
          </span>
          <div class="score-grid">
            <span>Dense {{ score(citation.vector_score) }}</span>
            <span>BM25 {{ score(citation.bm25_score) }}</span>
            <span>RRF {{ score(citation.rrf_score) }}</span>
            <span>Rerank {{ score(citation.rerank_score) }}</span>
            <span>CE {{ score(citation.cross_encoder_score) }}</span>
          </div>
          <div v-if="citation.metadata?.section_path" class="section-path">
            {{ citation.metadata.section_path }}
          </div>
          <h3>{{ citation.title }}</h3>
          <p>{{ citation.content }}</p>
          <a :href="citation.source_url" target="_blank" rel="noreferrer">
            打开来源
            <ExternalLink :size="14" />
          </a>
        </article>
      </div>

      <div v-else class="empty-state">
        提问后会在这里显示检索链路分数、章节路径和 freshness 状态。
      </div>
    </aside>
  </main>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr) 390px;
  background: #f6f7f9;
  color: #1f2933;
}

.sidebar,
.sources {
  background: #fff;
  border-right: 1px solid #e5e7eb;
  padding: 20px;
  overflow: auto;
}

.sources {
  border-right: 0;
  border-left: 1px solid #e5e7eb;
}

.brand,
.section-title,
.sources-header,
.topbar,
.source-topline,
.admin-source,
.eval-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.brand {
  justify-content: flex-start;
  margin-bottom: 24px;
}

.brand-mark,
.avatar {
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  border-radius: 8px;
  background: #0f766e;
  color: white;
}

h1,
h2,
h3,
p {
  margin: 0;
}

h1,
h2 {
  font-size: 18px;
}

h3 {
  font-size: 15px;
}

.brand p,
.eyebrow,
.section-title,
.message-meta,
.pipeline-line,
.section-path,
.admin-source span,
.eval-row span,
.empty-state {
  color: #667085;
  font-size: 13px;
}

.side-section {
  margin-bottom: 22px;
}

.section-title {
  justify-content: flex-start;
  margin-bottom: 10px;
  font-weight: 700;
}

.question-button,
.procedure-button,
.admin-actions button,
.view-switch button {
  width: 100%;
  border: 1px solid #d0d5dd;
  background: #fff;
  color: #344054;
  border-radius: 8px;
  padding: 10px 12px;
  margin-bottom: 8px;
  text-align: left;
  cursor: pointer;
}

.procedure-button strong,
.procedure-button span {
  display: block;
}

.stats-grid,
.admin-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.stats-grid div,
.admin-stats div,
.freshness-mini span {
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 10px;
  background: #f9fafb;
}

.stats-grid strong,
.stats-grid span,
.admin-stats strong,
.admin-stats span {
  display: block;
}

.freshness-mini {
  display: grid;
  gap: 8px;
}

.chat-area {
  display: grid;
  grid-template-rows: auto 1fr auto auto;
  min-width: 0;
}

.topbar {
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  padding: 18px 22px;
}

.view-switch {
  display: flex;
  gap: 8px;
}

.view-switch button {
  width: auto;
  margin: 0;
}

.view-switch .active {
  background: #0f766e;
  border-color: #0f766e;
  color: #fff;
}

.messages,
.admin-panel {
  padding: 24px;
  overflow: auto;
}

.message {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.message.user {
  flex-direction: row-reverse;
}

.message.user .bubble {
  background: #0f766e;
  color: white;
}

.bubble {
  max-width: min(760px, 80%);
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 12px 14px;
  line-height: 1.65;
  white-space: pre-wrap;
}

.muted {
  color: #667085;
}

.composer {
  display: grid;
  grid-template-columns: 1fr 48px;
  gap: 10px;
  padding: 18px 22px;
  background: #fff;
  border-top: 1px solid #e5e7eb;
}

textarea {
  resize: none;
  border: 1px solid #d0d5dd;
  border-radius: 8px;
  padding: 12px;
  font: inherit;
}

.send-button,
.admin-actions button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.send-button {
  border: 0;
  border-radius: 8px;
  background: #0f766e;
  color: #fff;
  cursor: pointer;
}

.send-button:disabled,
.admin-actions button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.admin-actions {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin: 18px 0;
}

.admin-actions button {
  margin: 0;
}

.admin-section,
.source-item {
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 14px;
  margin-bottom: 14px;
}

.admin-section h3 {
  margin-bottom: 12px;
}

.admin-source,
.eval-row {
  align-items: flex-start;
  padding: 10px 0;
  border-top: 1px solid #eef0f3;
}

.admin-source:first-of-type,
.eval-row:first-of-type {
  border-top: 0;
}

.source-list {
  display: grid;
  gap: 12px;
}

.pipeline-line {
  padding: 10px;
  margin: 12px 0;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: #f9fafb;
  line-height: 1.5;
}

.score-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
  margin: 10px 0;
}

.score-grid span {
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  padding: 5px 7px;
  font-size: 12px;
  color: #475467;
  background: #f9fafb;
}

.section-path {
  margin: 8px 0;
}

.source-item p {
  margin: 8px 0;
  color: #475467;
  font-size: 13px;
  line-height: 1.55;
  max-height: 160px;
  overflow: hidden;
}

.source-item a {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #0f766e;
  text-decoration: none;
  font-size: 13px;
}

.freshness-badge,
.eval-tags span {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  border-radius: 999px;
  padding: 3px 8px;
  font-size: 12px;
  font-weight: 700;
  background: #eef2f6;
  color: #475467;
}

.freshness-badge.fresh,
.eval-tags .ok {
  background: #dcfce7;
  color: #166534;
}

.freshness-badge.stale {
  background: #fee2e2;
  color: #991b1b;
}

.freshness-badge.unknown {
  background: #fef3c7;
  color: #92400e;
}

.admin-output {
  white-space: pre-wrap;
  background: #101828;
  color: #e5e7eb;
  border-radius: 8px;
  padding: 12px;
  overflow: auto;
}

.error-text {
  color: #b42318;
  padding: 0 22px 12px;
}

.spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 1100px) {
  .app-shell {
    grid-template-columns: 240px minmax(0, 1fr);
  }

  .sources {
    display: none;
  }
}

@media (max-width: 760px) {
  .app-shell {
    grid-template-columns: 1fr;
  }

  .sidebar {
    display: none;
  }

  .admin-actions,
  .admin-stats {
    grid-template-columns: 1fr;
  }
}
</style>
