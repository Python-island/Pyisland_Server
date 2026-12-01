<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '../api/client'

const loading = ref(false)
const result = ref(null)
const errorMessage = ref('')
const checkedAt = ref('')
const checkingError = ref(false)
const errorCheck = ref(null)

const statusLabel = computed(() => {
  if (loading.value) return '正在连接'
  if (errorMessage.value) return '连接失败'
  return result.value ? '连接正常' : '等待检查'
})

async function checkHealth() {
  loading.value = true
  result.value = null
  errorMessage.value = ''
  checkedAt.value = ''
  try {
    const { data } = await api.get('health/')
    if (data?.status !== 'ok') {
      throw new Error('服务返回了非预期的数据，请检查健康检查接口。')
    }
    result.value = data
    checkedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    loading.value = false
  }
}

async function checkMissingEndpoint() {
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

onMounted(checkHealth)
</script>

<template>
  <section class="welcome">
    <p class="eyebrow">欢迎来到 Pyisland</p>
    <h1>论坛，从这里开始。</h1>
    <p class="intro">先让服务连接起来，再一步步加入板块、帖子与评论。</p>
  </section>

  <el-card class="connection-card" shadow="never">
    <template #header>
      <div class="card-heading">
        <div>
          <h2>服务连接检查</h2>
          <p class="secondary">通过前端代理，向后端发起真实请求。</p>
        </div>
        <el-tag :type="errorMessage ? 'danger' : result ? 'success' : 'info'" role="status">
          {{ statusLabel }}
        </el-tag>
      </div>
    </template>

    <div class="endpoint-row">
      <span class="method">GET</span>
      <code>/api/health/</code>
    </div>

    <div aria-live="polite" :aria-busy="loading">
      <p v-if="loading" class="secondary">正在等待后端响应…</p>
      <el-alert
        v-else-if="errorMessage"
        title="暂时无法连接后端"
        :description="errorMessage"
        type="error"
        show-icon
        :closable="false"
      />
      <template v-else-if="result">
        <pre class="response-data">{{ JSON.stringify(result, null, 2) }}</pre>
        <p class="secondary check-time">最近检查：{{ checkedAt }}</p>
      </template>
    </div>

    <div class="actions">
      <el-button type="primary" :loading="loading" @click="checkHealth">重新检查连接</el-button>
      <el-button :loading="checkingError" @click="checkMissingEndpoint">验证错误提示</el-button>
    </div>
    <el-alert
      v-if="errorCheck"
      class="error-check"
      :title="errorCheck.message"
      :type="errorCheck.type"
      show-icon
      :closable="false"
    />
  </el-card>

  <p class="next-step">下一步：建立用户、板块、帖子和评论的数据模型。</p>
</template>
