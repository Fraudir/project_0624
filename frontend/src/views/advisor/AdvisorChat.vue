<template>
  <div class="page-wrap">
    <div class="chat-container">
      <!-- 对话区 -->
      <div class="chat-messages" ref="msgContainer">
        <!-- 欢迎消息 -->
        <div class="msg welcome">
          <div class="msg-avatar">🤖</div>
          <div class="msg-bubble">
            <p><strong>您好！我是您的智能投顾助手。</strong></p>
            <p>您可以告诉我您的投资需求，比如：</p>
            <ul>
              <li>"我有10万闲钱，3年内不用，希望稳健增值"</li>
              <li>"推荐几只低风险的债券基金"</li>
              <li>"帮我看看持仓有哪些风险"</li>
            </ul>
            <p class="tip">建议先完成<a href="javascript:void(0)" @click="$router.push('/advisor/risk-test')">风险测评</a>，获得更精准的建议。</p>
          </div>
        </div>

        <!-- 对话消息 -->
        <div v-for="(msg, idx) in messages" :key="idx" :class="['msg', msg.role]">
          <div class="msg-avatar">{{ msg.role === 'user' ? '👤' : '🤖' }}</div>
          <div class="msg-bubble">
            <!-- 用户消息直接显示内容 -->
            <div v-if="msg.role === 'user'">{{ msg.content }}</div>
            <!-- 助手消息：Markdown渲染 + 流式光标 -->
            <div v-else-if="msg.advice" v-html="formatAdvice(msg.advice) + (msg.streaming ? '<span class=\"stream-cursor\">|</span>' : '')"></div>
            <!-- 产品推荐卡片 -->
            <div v-if="msg.recommendations?.length" class="product-cards">
              <div v-for="p in msg.recommendations" :key="p.product_code" class="product-card">
                <div class="pc-header">
                  <span class="pc-name">{{ p.product_name }}</span>
                  <el-tag size="small">{{ p.allocation_ratio }}%</el-tag>
                </div>
                <div class="pc-code">{{ p.product_code }}</div>
                <div class="pc-reason" v-if="p.reason">{{ p.reason }}</div>
              </div>
            </div>
            <!-- Agent 调用信息 -->
            <div v-if="msg.agentsCalled?.length" class="agent-info">
              <span class="agent-tag">🤖 {{ msg.agentsCalled.join(' + ') }}</span>
              <span v-if="msg.latencyMs" class="agent-latency">{{ msg.latencyMs }}ms</span>
            </div>
            <!-- 风险提示 -->
            <RiskDisclaimer v-if="msg.role === 'assistant' && msg.showDisclaimer && !msg.streaming" />
          </div>
        </div>
      </div>

      <!-- 输入区 -->
      <div class="chat-input">
        <el-input
          v-model="input"
          placeholder="描述您的投资需求..."
          @keydown.enter="sendMessage"
          :disabled="loading"
          size="large"
          clearable
        >
          <template #append>
            <el-button type="primary" :loading="loading" @click="sendMessage" :icon="Promotion">
              {{ loading ? '生成中' : '发送' }}
            </el-button>
          </template>
        </el-input>
        <div class="quick-actions">
          <el-tag v-for="q in quickQueries" :key="q" @click="input=q" class="quick-tag">
            {{ q }}
          </el-tag>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted } from 'vue'
import { Promotion } from '@element-plus/icons-vue'
import { advisorApi } from '@/api/advisor'
import RiskDisclaimer from '@/components/RiskDisclaimer.vue'

const messages = ref([])
const input = ref('')
const loading = ref(false)
const msgContainer = ref(null)

const quickQueries = ['稳健理财推荐', '低风险债券基金', '适合长期定投的基金']

function formatAdvice(text) {
  if (!text) return ''
  return text
    .replace(/\n/g, '<br>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/^[-*] (.+)$/gm, '&bull; $1')
    .replace(/^### (.+)$/gm, '<h4>$1</h4>')
}

async function sendMessage() {
  const msg = input.value.trim()
  if (!msg || loading.value) return

  // 1. 添加用户消息
  messages.value.push({ role: 'user', content: msg })
  input.value = ''
  loading.value = true

  // 2. 创建空的助手消息占位（流式填充）
  const assistantIdx = messages.value.length
  messages.value.push({
    role: 'assistant',
    advice: '',
    recommendations: [],
    agentsCalled: [],
    showDisclaimer: false,
    streaming: true,
  })
  scrollBottom()

  try {
    const token = localStorage.getItem('token')
    const response = await fetch('/api/v1/advisor/stream', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify({ message: msg }),
    })

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`)
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''  // 保留最后不完整的行

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        const jsonStr = line.slice(6)
        if (jsonStr === '[DONE]') continue

        try {
          const data = JSON.parse(jsonStr)
          const current = messages.value[assistantIdx]

          if (data.type === 'meta') {
            // Agent 元信息
            current.agentsCalled = data.agents || []
            current.latencyMs = null
          } else if (data.type === 'chunk') {
            // 流式内容追加
            current.advice += data.content
            scrollBottom()
          } else if (data.type === 'done') {
            // 流式结束
            current.streaming = false
            current.showDisclaimer = true
            current.latencyMs = data.total_latency_ms ? Math.round(data.total_latency_ms) : null
          }
        } catch {
          // 忽略 JSON 解析错误（不完整的 SSE 帧）
        }
      }
    }
  } catch (e) {
    // 出错时显示错误消息
    messages.value[assistantIdx].advice = '抱歉，服务暂时不可用，请稍后重试。'
    messages.value[assistantIdx].streaming = false
    messages.value[assistantIdx].showDisclaimer = true
    console.error('Stream error:', e)
  } finally {
    loading.value = false
    // 确保流式标记关闭
    if (messages.value[assistantIdx]) {
      messages.value[assistantIdx].streaming = false
    }
    scrollBottom()
  }
}

function scrollBottom() {
  nextTick(() => {
    if (msgContainer.value) {
      msgContainer.value.scrollTop = msgContainer.value.scrollHeight
    }
  })
}

onMounted(() => {
  // 加载历史消息（非流式渲染）
  advisorApi.history({ page_size: 5 }).then(res => {
    const items = res.data?.items || []
    for (const item of items) {
      if (item.user_query) {
        messages.value.push({ role: 'user', content: item.user_query })
      }
      if (item.agent_analysis) {
        messages.value.push({
          role: 'assistant',
          advice: item.agent_analysis,
          recommendations: [],
          agentsCalled: [],
          showDisclaimer: true,
          streaming: false,
        })
      }
    }
  }).catch(() => {})
})
</script>

<style scoped>
.page-wrap { max-width: 800px; margin: 0 auto; height: calc(100vh - 100px); }
.chat-container { display: flex; flex-direction: column; height: 100%; background: #fff; border-radius: 8px; overflow: hidden; }
.chat-messages { flex: 1; overflow-y: auto; padding: 20px; }
.msg { display: flex; gap: 12px; margin-bottom: 20px; }
.msg.user { flex-direction: row-reverse; }
.msg-avatar { width: 36px; height: 36px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 18px; background: #f0f2f5; flex-shrink: 0; }
.msg-bubble { max-width: 75%; padding: 12px 16px; border-radius: 12px; background: #f0f2f5; line-height: 1.6; }
.msg.user .msg-bubble { background: #409EFF; color: #fff; }
.msg.assistant .msg-bubble { background: #f0f2f5; }
.welcome .msg-bubble { background: #ecf5ff; }
.welcome ul { margin: 8px 0; padding-left: 20px; }
.welcome .tip { font-size: 12px; color: #909399; margin-top: 8px; }
.product-cards { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 8px; }
.product-card { border: 1px solid #e6e6e6; border-radius: 6px; padding: 10px 12px; min-width: 160px; background: #fff; }
.pc-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }
.pc-name { font-weight: 600; font-size: 14px; color: #303133; }
.pc-code { font-size: 12px; color: #909399; }
.pc-reason { font-size: 12px; color: #606266; margin-top: 4px; }
.agent-info { margin-top: 8px; font-size: 12px; color: #909399; display: flex; gap: 12px; align-items: center; }
.agent-tag { background: #ecf5ff; padding: 2px 8px; border-radius: 4px; color: #409EFF; }
.agent-latency { color: #c0c4cc; }
.stream-cursor { animation: blink 1s infinite; color: #409EFF; font-weight: bold; }
@keyframes blink { 0%,50% { opacity: 1; } 51%,100% { opacity: 0; } }
.chat-input { padding: 16px 20px; border-top: 1px solid #e6e6e6; background: #fff; }
.quick-actions { margin-top: 10px; display: flex; gap: 8px; flex-wrap: wrap; }
.quick-tag { cursor: pointer; }
</style>
