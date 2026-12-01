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

    <!-- 动态检查结果通过无障碍属性通知读屏软件，不必反复刷新整个页面。 -->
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

  <p class="next-step">数据模型已建立，下一步接入板块、帖子和评论的只读展示。</p>
</template>
