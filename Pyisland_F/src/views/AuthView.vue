<script setup>
import { computed, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import { useAuthStore } from '../stores/auth'
import { safeReturnPath } from '../auth/redirect'
import CommunityArtwork from '../components/CommunityArtwork.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const registering = computed(() => route.name === 'register')
const formRef = ref()
const submitting = ref(false)
const message = ref('')
const fields = reactive({ username: '', email: '', password: '', password_confirm: '' })
const returnPath = computed(() => safeReturnPath(route.query.redirect))

// 表单先检查必填和确认值；最终密码强度及用户名唯一性由 Django 判断。
const rules = computed(() => ({
  username: [{ required: true, message: '请输入用户名。' }, { maxLength: 150, message: '用户名不能超过 150 个字符。' }],
  email: [{ type: 'email', message: '请输入有效的邮箱地址。' }],
  password: [{ required: true, message: '请输入密码。' }],
  password_confirm: [{ required: true, message: '请再次输入密码。' }, {
    validator: (value, callback) => callback(value === fields.password ? undefined : '两次输入的密码不一致。'),
  }],
}))

function showError(error) {
  // 后端字段错误逐项回填，未知字段和网络故障在表单上方显示。
  const data = error.response?.data
  if (error.response?.status === 400 && data && typeof data === 'object') {
    const general = []
    for (const [key, value] of Object.entries(data)) {
      const text = (Array.isArray(value) ? value : [value]).join(' ')
      if (key in fields) formRef.value?.setFields({ [key]: { status: 'error', message: text } })
      else general.push(text)
    }
    message.value = general.join(' ')
  } else {
    message.value = error.response?.status === 401 ? '用户名或密码不正确，或账号已停用。' : error.message
  }
}

async function submit() {
  if (submitting.value) return
  submitting.value = true
  message.value = ''
  try {
    if (registering.value) {
      const created = await auth.register({ ...fields, username: fields.username.trim() })
      // 创建成功后转到登录，明确区分注册与签发令牌，避免重复提交已创建的账号。
      Message.success('注册成功，请使用新账号登录。')
      await router.replace({ name: 'login', query: { redirect: returnPath.value, username: created.username } })
    } else {
      await auth.login({ username: fields.username.trim(), password: fields.password })
      await router.replace(returnPath.value)
    }
  } catch (error) { showError(error) }
  finally { submitting.value = false }
}

// 注册跳转只携带用户名，不在地址或持久化存储中传递密码。
if (!registering.value && typeof route.query.username === 'string') fields.username = route.query.username
</script>

<template>
  <section class="auth-layout">
    <div class="auth-intro">
      <p class="eyebrow">PYISLAND COMMUNITY</p>
      <h1>{{ registering ? '从这里，加入讨论。' : '欢迎回到 Pyisland。' }}</h1>
      <p class="intro">分享学习中的发现，听见不同的想法。<br>和社区一起，把问题聊明白。</p>
      <RouterLink class="home-link" to="/">← 先逛逛社区</RouterLink>
      <CommunityArtwork />
    </div>
    <a-card class="auth-card" :bordered="true">
      <h2>{{ registering ? '创建账号' : '登录账号' }}</h2>
      <p class="secondary auth-description">{{ registering ? '填写以下信息，成为社区的一员。' : '登录后查看你的账号信息。' }}</p>
      <a-alert v-if="message" type="error" class="auth-error" role="alert">{{ message }}</a-alert>
      <a-form ref="formRef" :model="fields" :rules="rules" layout="vertical" :disabled="submitting" @submit-success="submit">
        <a-form-item field="username" label="用户名" :validate-trigger="['input', 'blur']">
          <a-input v-model="fields.username" name="username" aria-label="用户名" autocomplete="username" placeholder="请输入用户名" :max-length="150" />
        </a-form-item>
        <a-form-item v-if="registering" field="email" label="邮箱（选填）" :validate-trigger="['input', 'blur']">
          <a-input v-model="fields.email" name="email" aria-label="邮箱（选填）" autocomplete="email" placeholder="你的邮箱地址" :max-length="254" />
        </a-form-item>
        <a-form-item field="password" label="密码" :validate-trigger="['input', 'blur']">
          <a-input-password v-model="fields.password" name="password" aria-label="密码" :autocomplete="registering ? 'new-password' : 'current-password'" placeholder="请输入密码" :max-length="4096" />
          <template v-if="registering" #extra>至少 8 位，避免常见密码、纯数字及与用户名相似的内容。</template>
        </a-form-item>
        <a-form-item v-if="registering" field="password_confirm" label="确认密码" :validate-trigger="['input', 'blur']">
          <a-input-password v-model="fields.password_confirm" name="password_confirm" aria-label="确认密码" autocomplete="new-password" placeholder="请再次输入密码" :max-length="4096" />
        </a-form-item>
        <a-button type="primary" html-type="submit" long size="large" :loading="submitting">{{ registering ? '创建账号' : '登录' }}</a-button>
      </a-form>
      <p class="auth-switch">
        {{ registering ? '已有账号？' : '还没有账号？' }}
        <RouterLink :to="{ name: registering ? 'login' : 'register', query: { redirect: returnPath } }">{{ registering ? '去登录' : '加入 Pyisland' }}</RouterLink>
      </p>
    </a-card>
  </section>
</template>
