<script setup>
import { reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import { useAuthStore } from '../stores/auth'
import { formatDate } from '../utils/display'
import UserAvatar from '../components/UserAvatar.vue'

// 本页读取并修改本人资料；头像与文字资料一起通过 PATCH 提交，服务端负责最终校验。
const auth = useAuthStore()
const formRef = ref()
const fields = reactive({ email: auth.user?.email || '', bio: auth.user?.bio || '' })
const avatarFile = ref(null)
const avatarPreview = ref('')
const saving = ref(false)
const message = ref('')

const rules = {
  email: [{ type: 'email', message: '请输入有效的邮箱地址。' }],
  bio: [{ maxLength: 500, message: '个人简介不能超过 500 个字符。' }],
}

// 浏览器端先拦明显的类型和大小问题，避免无意义的上传；服务端仍会复核。
function chooseAvatar(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    message.value = '头像仅支持 JPEG、PNG 或 WebP 图片。'
    return
  }
  if (file.size > 2 * 1024 * 1024) {
    message.value = '头像不能超过 2 MB。'
    return
  }
  message.value = ''
  if (avatarPreview.value) URL.revokeObjectURL(avatarPreview.value)
  avatarFile.value = file
  avatarPreview.value = URL.createObjectURL(file)
}

function showError(error) {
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
    message.value = error.message
  }
}

async function save() {
  // 提交期间锁定按钮，防止慢网络下重复上传或重复保存。
  if (saving.value) return
  saving.value = true
  message.value = ''
  const payload = new FormData()
  payload.append('email', fields.email.trim())
  payload.append('bio', fields.bio)
  if (avatarFile.value) payload.append('avatar', avatarFile.value)
  try {
    await auth.updateProfile(payload)
    avatarFile.value = null
    if (avatarPreview.value) { URL.revokeObjectURL(avatarPreview.value); avatarPreview.value = '' }
    Message.success('资料已更新。')
  } catch (error) { showError(error) }
  finally { saving.value = false }
}
</script>

<template>
  <section class="account-layout">
    <p class="eyebrow">MY ACCOUNT</p>
    <h1>我的账号</h1>
    <a-card v-if="auth.user" class="content-card">
      <div class="account-heading">
        <UserAvatar v-if="auth.user" :user="{ ...auth.user, avatar: avatarPreview || auth.user.avatar }" :size="56" />
        <div>
          <h2>{{ auth.user.username }}</h2>
          <p class="secondary">加入于 {{ formatDate(auth.user.date_joined) }} · <RouterLink class="profile-link" :to="{ name: 'user', params: { id: auth.user.id } }">查看我的公开主页</RouterLink></p>
        </div>
      </div>
      <div class="avatar-editor">
        <label class="avatar-pick">
          <input type="file" accept="image/jpeg,image/png,image/webp" @change="chooseAvatar" />
          <span>更换头像</span>
        </label>
        <span class="secondary">支持 JPEG、PNG、WebP，最大 2 MB。</span>
      </div>

      <a-alert v-if="message" type="error" class="editor-error" role="alert">{{ message }}</a-alert>
      <a-form ref="formRef" :model="fields" :rules="rules" layout="vertical" :disabled="saving" @submit-success="save">
        <a-form-item field="email" label="邮箱（仅自己可见）" :validate-trigger="['input', 'blur']">
          <a-input v-model="fields.email" placeholder="用于账号联系，不会公开" :max-length="254" />
        </a-form-item>
        <a-form-item field="bio" label="个人简介（公开展示）" :validate-trigger="['input', 'blur']">
          <a-textarea v-model="fields.bio" placeholder="介绍一下自己…" :max-length="500" show-word-limit :auto-size="{ minRows: 4, maxRows: 8 }" />
        </a-form-item>
        <div class="editor-actions">
          <a-button type="primary" html-type="submit" :loading="saving">保存资料</a-button>
          <RouterLink to="/">返回社区</RouterLink>
        </div>
      </a-form>
    </a-card>
  </section>
</template>
