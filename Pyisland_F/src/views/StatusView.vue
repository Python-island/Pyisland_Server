<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '../api/client'

// 将连接检查和错误提示检查的状态分开，避免两类操作互相覆盖。
const loading = ref(false)
const result = ref(null)
const errorMessage = ref('')
const checkedAt = ref('')
const checkingError = ref(false)
const errorCheck = ref(null)

const statusLabel = computed(() => {
  // 请求中优先显示等待状态，再根据错误或结果决定最终文案。
  if (loading.value) return '正在连接'
  if (errorMessage.value) return '连接失败'
  return result.value ? '连接正常' : '等待检查'
})

async function checkHealth() {
  // 每次请求先清除旧结果，避免后端断开后仍显示上次成功的内容。
  loading.value = true
  result.value = null
  errorMessage.value = ''
  checkedAt.value = ''
  try {
    const { data } = await api.get('health/')
    // HTTP 200 不一定代表接口数据正确，还需要验证约定的 JSON 字段。
    if (data?.status !== 'ok') {
      throw new Error('服务返回了非预期的数据，请检查健康检查接口。')
    }
    result.value = data
    checkedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    // 无论成功、报错还是超时，都要恢复按钮可点击状态。
    loading.value = false
  }
}

async function checkMissingEndpoint() {
  // 故意访问不存在的接口；只有收到真实 404 才算错误提示验证通过。
  checkingError.value = true
  errorCheck.value = null
  try {
    await api.get('health-missing/')
    errorCheck.value = { type: 'error', message: '预期返回 404，接口却返回成功，请检查路由。' }
  } catch (error) {
    errorCheck.value = {
      type: error.response?.status === 404 ? 'success' : 'error',
      message:
        error.response?.status === 404
          ? `错误提示验证通过：${error.message}`
          : `验证未完成：${error.message}`,
    }
  } finally {
    checkingError.value = false
  }
}

// 页面首次显示时自动检查，用户也可以通过按钮重新请求。
onMounted(checkHealth)
</script>

<template>
  <div class="status-container">
  <section class="welcome">
    <p class="eyebrow">服务状态</p>
    <h1>检查论坛连接</h1>
    <p class="intro">确认当前页面能通过代理访问后端服务。</p>
  </section>

  <a-card class="connection-card">
    <!-- Arco 卡片通过 title 插槽自定义标题区域。 -->
    <template #title>
      <div class="card-heading">
        <div>
          <h2>服务连接检查</h2>
          <p class="secondary">通过前端代理，向后端发起真实请求。</p>
        </div>
        <a-tag :color="errorMessage ? 'red' : result ? 'green' : 'gray'" role="status">
          {{ statusLabel }}
        </a-tag>
      </div>
    </template>

    <div class="endpoint-row">
      <span class="method">GET</span>
      <code>/api/health/</code>
    </div>

    <!-- 动态检查结果通过无障碍属性通知读屏软件，不必反复刷新整个页面。 -->
    <div aria-live="polite" :aria-busy="loading">
      <p v-if="loading" class="secondary">正在等待后端响应…</p>
      <!-- Arco 提示的详细内容使用默认插槽，标题与正文分别展示。 -->
      <a-alert
        v-else-if="errorMessage"
        title="暂时无法连接后端"
        type="error"
        show-icon
        :closable="false"
      >
        {{ errorMessage }}
      </a-alert>
      <template v-else-if="result">
        <pre class="response-data">{{ JSON.stringify(result, null, 2) }}</pre>
        <p class="secondary check-time">最近检查：{{ checkedAt }}</p>
      </template>
    </div>

    <div class="actions">
      <a-button type="primary" :loading="loading" @click="checkHealth">重新检查连接</a-button>
      <a-button :loading="checkingError" @click="checkMissingEndpoint">验证错误提示</a-button>
    </div>
    <a-alert
      v-if="errorCheck"
      class="error-check"
      :type="errorCheck.type"
      show-icon
      :closable="false"
    >
      {{ errorCheck.message }}
    </a-alert>
  </a-card>

  <p class="next-step"><RouterLink to="/">返回社区首页</RouterLink></p>
  </div>
</template>
