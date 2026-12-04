<script setup>
import { computed, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import { createPost, getBoards, getPost, updatePost } from '../api/forum'
import { useAuthStore } from '../stores/auth'
import MarkdownContent from '../components/MarkdownContent.vue'

// 同一个页面承担发帖与编辑：路由名决定模式，路由守卫保证只有登录用户能进入。
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const editing = computed(() => route.name === 'post-edit')
const postId = computed(() => route.params.id)

const formRef = ref()
const submitting = ref(false)
const loading = ref(true)
const loadError = ref('')
const forbidden = ref(false)
const boards = ref([])
const fields = reactive({ board: undefined, title: '', content: '', tags: [] })
const message = ref('')
// 编辑与预览共用同一份 Markdown 原文，切换不会提交或丢失内容。
const previewing = ref(false)

// 前端只做体验层校验，长度上限与后端模型保持一致，最终以服务端 400 回显为准。
const rules = {
  board: [{ required: true, message: '请选择所属板块。' }],
  title: [{ required: true, message: '请输入标题。' }, { maxLength: 200, message: '标题不能超过 200 个字符。' }],
  content: [{ required: true, message: '请输入正文。' }, { maxLength: 100000, message: '正文不能超过 100000 个字符。' }],
}

async function loadInitialData() {
  try {
    // 板块选项与侧边栏一样读取第一页；当前原型板块数量有限，暂不需要远程搜索。
    const boardPage = await getBoards(1)
    boards.value = boardPage.results
    if (editing.value) {
      const post = await getPost(postId.value)
      // 按钮隐藏只是体验，越权仍由后端 403 拦截；这里给出明确的无权限说明。
      if (post.author.id !== auth.user.id) {
        forbidden.value = true
        return
      }
      fields.board = post.board.slug
      fields.title = post.title
      fields.content = post.content
      fields.tags = post.tags.map((tag) => tag.name)
    }
  } catch (error) {
    loadError.value = error.response?.status === 404 ? '帖子不存在或已被删除。' : error.message
  } finally {
    loading.value = false
  }
}
loadInitialData()

function showError(error) {
  // 与登录页一致：后端字段错误逐项回填，未知字段和网络故障在表单上方统一提示。
  const data = error.response?.data
  if (error.response?.status === 400 && data && typeof data === 'object') {
    const general = []
    for (const [key, value] of Object.entries(data)) {
      const text = (Array.isArray(value) ? value : [value]).join(' ')
      if (key in fields) formRef.value?.setFields({ [key]: { status: 'error', message: text } })
      else general.push(text)
    }
    message.value = general.join(' ')
  } else if (error.response?.status === 403) {
    message.value = '只有作者本人才能修改这篇帖子。'
  } else {
    message.value = error.message
  }
}

function normalizeTags(values) {
  // 与后端一致：去掉空白和开头 #，按大小写不敏感去重，空项丢弃。
  const seen = new Set()
  return (values || []).map((value) => String(value).trim().replace(/^#+/, '').trim())
    .filter((value) => {
      if (!value) return false
      const key = value.toLowerCase()
      if (seen.has(key)) return false
      seen.add(key)
      return true
    })
}

async function submit() {
  // 提交期间锁定按钮，避免网络慢时重复创建帖子。
  if (submitting.value) return
  const tags = normalizeTags(fields.tags)
  if (tags.length > 5) {
    message.value = '最多添加 5 个标签。'
    return
  }
  if (tags.some((tag) => tag.length > 30)) {
    message.value = '单个标签不能超过 30 个字符。'
    return
  }
  submitting.value = true
  message.value = ''
  const payload = { board: fields.board, title: fields.title.trim(), content: fields.content, tags }
  try {
    if (editing.value) {
      const updated = await updatePost(postId.value, payload)
      Message.success('帖子已更新。')
      await router.replace({ name: 'post', params: { id: updated.id } })
    } else {
      const created = await createPost(payload)
      Message.success('发帖成功。')
      await router.replace({ name: 'post', params: { id: created.id } })
    }
  } catch (error) { showError(error) }
  finally { submitting.value = false }
}
</script>

<template>
  <div class="editor-container">
    <a-breadcrumb class="breadcrumbs">
      <a-breadcrumb-item><RouterLink to="/">社区首页</RouterLink></a-breadcrumb-item>
      <a-breadcrumb-item>{{ editing ? '编辑帖子' : '发表帖子' }}</a-breadcrumb-item>
    </a-breadcrumb>
    <a-card class="content-card editor-card">
      <div v-if="loading" class="loading-panel" role="status"><a-spin :loading="true" tip="正在准备表单…" /></div>
      <div v-else-if="loadError" class="error-panel">
        <a-alert type="error" title="表单暂时无法加载">{{ loadError }}</a-alert>
        <div class="actions"><RouterLink to="/">返回社区首页</RouterLink></div>
      </div>
      <div v-else-if="forbidden" class="error-panel">
        <a-alert type="warning" title="无权编辑这篇帖子">只有作者本人才能修改自己的内容。</a-alert>
        <div class="actions"><RouterLink :to="{ name: 'post', params: { id: postId } }">返回帖子详情</RouterLink></div>
      </div>
      <template v-else>
        <h1 class="editor-title">{{ editing ? '编辑帖子' : '发表帖子' }}</h1>
        <a-alert v-if="message" type="error" class="editor-error" role="alert">{{ message }}</a-alert>
        <a-form ref="formRef" :model="fields" :rules="rules" layout="vertical" :disabled="submitting" @submit-success="submit">
          <a-form-item field="board" label="所属板块" :validate-trigger="['change', 'blur']">
            <a-select v-model="fields.board" placeholder="请选择板块" aria-label="所属板块">
              <a-option v-for="board in boards" :key="board.id" :value="board.slug">{{ board.name }}</a-option>
            </a-select>
          </a-form-item>
          <a-form-item field="title" label="标题" :validate-trigger="['input', 'blur']">
            <a-input v-model="fields.title" name="title" aria-label="标题" placeholder="用一句话概括你想讨论的内容" :max-length="200" show-word-limit />
          </a-form-item>
          <a-form-item field="tags" label="标签">
            <a-input-tag v-model="fields.tags" allow-clear placeholder="输入标签后按回车，最多 5 个" aria-label="帖子标签" />
            <p class="field-hint">标签用于跨板块聚合主题，单个不超过 30 个字符。</p>
          </a-form-item>
          <a-form-item field="content" label="正文" :validate-trigger="['input', 'blur']">
            <!-- 支持 Markdown；预览与详情页使用同一套消毒渲染，所见即所得。 -->
            <div class="editor-modes" role="tablist" aria-label="正文编辑方式">
              <a-button size="mini" :type="previewing ? 'secondary' : 'primary'" @click="previewing = false">编辑</a-button>
              <a-button size="mini" :type="previewing ? 'primary' : 'secondary'" @click="previewing = true">预览</a-button>
              <span class="secondary">支持 Markdown 语法</span>
            </div>
            <a-textarea
              v-if="!previewing" v-model="fields.content" name="content" aria-label="正文"
              placeholder="写下你的想法、问题或分享，支持 Markdown…" :max-length="100000" :auto-size="{ minRows: 12, maxRows: 24 }"
            />
            <div v-else class="markdown-preview">
              <MarkdownContent v-if="fields.content.trim()" :source="fields.content" />
              <p v-else class="secondary">还没有内容可以预览。</p>
            </div>
          </a-form-item>
          <div class="editor-actions">
            <a-button type="primary" html-type="submit" :loading="submitting">{{ editing ? '保存修改' : '发表帖子' }}</a-button>
            <RouterLink v-if="editing" :to="{ name: 'post', params: { id: postId } }">取消并返回</RouterLink>
            <RouterLink v-else to="/">取消</RouterLink>
          </div>
        </a-form>
      </template>
    </a-card>
  </div>
</template>
