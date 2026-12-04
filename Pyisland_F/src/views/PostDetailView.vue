<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import { createComment, deletePost, getComments, getPost } from '../api/forum'
import { useAsyncResource } from '../composables/useAsyncResource'
import { useAuthStore } from '../stores/auth'
import { formatDate, formatRelativeTime, readPage } from '../utils/display'
import MarkdownContent from '../components/MarkdownContent.vue'
import UserAvatar from '../components/UserAvatar.vue'
import PostInteractions from '../components/PostInteractions.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const id = computed(() => route.params.id)
const page = computed(() => readPage(route.query.comments_page))
const pageSize = computed(() => readPage(route.query.page_size, 10, 50))
const { data: post, error, loading, reload } = useAsyncResource(id, getPost)
const commentParameters = computed(() => ({ id: id.value, page: page.value, pageSize: pageSize.value }))
// 帖子正文与评论分别请求，翻评论页不会重新加载正文，评论失败也不遮住帖子。
const { data: comments, error: commentError, loading: commentsLoading, reload: reloadComments } = useAsyncResource(commentParameters, getComments)
// 作者按钮只做体验层显隐，真正的改删权限由后端对象权限兜底。
const isAuthor = computed(() => auth.isLoggedIn && post.value?.author.id === auth.user.id)

const deleteVisible = ref(false)
const deleting = ref(false)
const commentText = ref('')
const commentSubmitting = ref(false)
const commentFormError = ref('')
// 楼中楼一次只展开一个回复框，避免多条评论同时出现多个输入区。
const replyTarget = ref(null)
const replyText = ref('')
const replySubmitting = ref(false)
const replyError = ref('')

function errorMessage(requestError, field = 'content') {
  // 400 字段错误就地显示；401 等由请求层统一处理登录跳转。
  const data = requestError.response?.data
  const value = data?.[field]
  if (value) return Array.isArray(value) ? value.join(' ') : value
  return requestError.message
}

function startReply(comment) {
  if (!auth.isLoggedIn) {
    router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  replyTarget.value = comment
  replyText.value = ''
  replyError.value = ''
}

function cancelReply() {
  replyTarget.value = null
  replyText.value = ''
  replyError.value = ''
}

async function submitReply() {
  if (replySubmitting.value || !replyTarget.value) return
  const content = replyText.value.trim()
  if (!content) {
    replyError.value = '回复内容不能为空。'
    return
  }
  replySubmitting.value = true
  replyError.value = ''
  try {
    await createComment(id.value, content, replyTarget.value.id)
    Message.success('回复已发表。')
    post.value.comment_count += 1
    cancelReply()
    // 回复不改变顶级评论分页，留在当前页按时间顺序刷新即可。
    reloadComments()
  } catch (requestError) {
    replyError.value = errorMessage(requestError, 'parent')
  } finally {
    replySubmitting.value = false
  }
}

function applyInteraction(state) {
  // 只合并互动相关字段，正文、作者等详情数据保持服务端原值。
  if (post.value) Object.assign(post.value, state)
}

function changePage(nextPage) {
  router.push({ query: { ...route.query, comments_page: nextPage === 1 ? undefined : String(nextPage) } })
}

async function confirmDelete() {
  // 锁定确认按钮，防止重复提交删除请求。
  if (deleting.value) return
  deleting.value = true
  try {
    const target = post.value
    await deletePost(id.value)
    Message.success('帖子已删除。')
    await router.replace({ name: 'board', params: { slug: target.board.slug } })
  } catch (requestError) {
    commentFormError.value = ''
    Message.error(requestError.message)
  } finally {
    deleting.value = false
    deleteVisible.value = false
  }
}

async function submitComment() {
  if (commentSubmitting.value) return
  const content = commentText.value.trim()
  if (!content) {
    commentFormError.value = '评论内容不能为空。'
    return
  }
  commentSubmitting.value = true
  commentFormError.value = ''
  try {
    await createComment(id.value, content)
    Message.success('评论已发表。')
    commentText.value = ''
    // 本地先更新总数，再跳到最后一页，确保新评论立即可见。
    const newCount = post.value.comment_count + 1
    post.value.comment_count = newCount
    const lastPage = Math.max(1, Math.ceil(newCount / pageSize.value))
    if (page.value === lastPage) reloadComments()
    else router.push({ query: { ...route.query, comments_page: lastPage === 1 ? undefined : String(lastPage) } })
  } catch (requestError) {
    commentFormError.value = errorMessage(requestError)
  } finally {
    commentSubmitting.value = false
  }
}
</script>

<template>
  <div class="detail-container">
    <div v-if="loading" class="loading-panel" role="status"><a-spin :loading="true" tip="正在加载帖子…" /></div>
    <a-card v-else-if="error" class="content-card error-panel">
      <a-alert type="error" :title="error.response?.status === 404 ? '帖子不存在或已被删除' : '帖子暂时无法加载'">{{ error.message }}</a-alert>
      <div class="actions"><a-button @click="reload">重新加载</a-button><RouterLink to="/">返回社区首页</RouterLink></div>
    </a-card>
    <template v-else-if="post">
      <a-breadcrumb class="breadcrumbs">
        <a-breadcrumb-item><RouterLink to="/">社区首页</RouterLink></a-breadcrumb-item>
        <a-breadcrumb-item><RouterLink :to="{ name: 'board', params: { slug: post.board.slug } }">{{ post.board.name }}</RouterLink></a-breadcrumb-item>
        <a-breadcrumb-item>帖子详情</a-breadcrumb-item>
      </a-breadcrumb>
      <a-card class="content-card post-card">
        <article>
          <div v-if="isAuthor" class="post-actions">
            <a-button size="small" @click="router.push({ name: 'post-edit', params: { id: post.id } })">编辑</a-button>
            <a-button size="small" status="danger" @click="deleteVisible = true">删除</a-button>
          </div>
          <div v-if="post.is_pinned || post.is_featured" class="post-flags"><a-tag v-if="post.is_pinned" color="arcoblue">置顶</a-tag><a-tag v-if="post.is_featured" color="orange">精选</a-tag></div>
          <h1 class="post-title">{{ post.title }}</h1>
          <div v-if="post.tags?.length" class="post-tags" aria-label="帖子标签">
            <RouterLink v-for="tag in post.tags" :key="tag.id" class="post-tag" :to="{ name: 'home', query: { tag: tag.name } }">#{{ tag.name }}</RouterLink>
          </div>
          <div class="post-meta detail-meta">
            <RouterLink :to="{ name: 'user', params: { id: post.author.id } }" class="meta-author"><UserAvatar :user="post.author" :size="32" /><span>{{ post.author.username }}</span></RouterLink>
            <time :datetime="post.created_at">{{ formatDate(post.created_at) }}</time><span>{{ post.view_count }} 次浏览</span>
          </div>
          <PostInteractions :post="post" large class="detail-interactions" @change="applyInteraction" />
          <!-- 正文由 Markdown 渲染并经 DOMPurify 消毒；原始内容仍以纯文本存库。 -->
          <MarkdownContent class="post-content" :source="post.content" />
        </article>
      </a-card>
      <a-card class="content-card comments-card">
        <template #title><div class="feed-heading"><h2>评论</h2><span class="secondary">{{ post.comment_count }} 条</span></div></template>
        <div v-if="commentsLoading" class="loading-panel" role="status"><a-spin :loading="true" tip="正在加载评论…" /></div>
        <div v-else-if="commentError" class="error-panel">
          <a-alert type="error" title="评论暂时无法加载">{{ commentError.message }}</a-alert>
          <div class="actions"><a-button @click="reloadComments">重试</a-button><a-button v-if="page > 1" @click="changePage(1)">回到评论第一页</a-button></div>
        </div>
        <template v-else-if="comments">
          <a-list v-if="comments.results.length" class="comment-list" :bordered="false">
            <a-list-item v-for="(comment, index) in comments.results" :key="comment.id">
              <article class="comment-row">
                <RouterLink :to="{ name: 'user', params: { id: comment.author.id } }"><UserAvatar :user="comment.author" :size="36" /></RouterLink>
                <div class="comment-body">
                  <div class="post-meta"><RouterLink :to="{ name: 'user', params: { id: comment.author.id } }"><strong>{{ comment.author.username }}</strong></RouterLink><time :datetime="comment.created_at" :title="formatDate(comment.created_at)">{{ formatRelativeTime(comment.created_at) }}</time><span>#{{ (page - 1) * pageSize + index + 1 }}</span></div>
                  <p class="comment-content">{{ comment.content }}</p>
                  <div class="comment-tools">
                    <a-button type="text" size="small" @click="startReply(comment)">回复</a-button>
                    <span v-if="comment.replies.length" class="secondary">{{ comment.replies.length }} 条回复</span>
                  </div>
                  <!-- 二级回复直接嵌在父评论下方，不再继续嵌套第三层。 -->
                  <div v-if="comment.replies.length" class="reply-list">
                    <article v-for="reply in comment.replies" :key="reply.id" class="comment-row reply-row">
                      <RouterLink :to="{ name: 'user', params: { id: reply.author.id } }"><UserAvatar :user="reply.author" :size="28" /></RouterLink>
                      <div class="comment-body">
                        <div class="post-meta"><RouterLink :to="{ name: 'user', params: { id: reply.author.id } }"><strong>{{ reply.author.username }}</strong></RouterLink><span class="secondary">回复 @{{ comment.author.username }}</span><time :datetime="reply.created_at" :title="formatDate(reply.created_at)">{{ formatRelativeTime(reply.created_at) }}</time></div>
                        <p class="comment-content reply-content">{{ reply.content }}</p>
                      </div>
                    </article>
                  </div>
                  <div v-if="replyTarget?.id === comment.id" class="reply-editor">
                    <p class="reply-editor-hint">回复 <strong>@{{ comment.author.username }}</strong></p>
                    <a-alert v-if="replyError" type="error" class="comment-form-error" role="alert">{{ replyError }}</a-alert>
                    <a-textarea v-model="replyText" :max-length="10000" :auto-size="{ minRows: 3, maxRows: 8 }" placeholder="写下你的回复…" aria-label="回复正文" />
                    <div class="comment-editor-actions">
                      <a-button size="small" @click="cancelReply">取消</a-button>
                      <a-button type="primary" size="small" :loading="replySubmitting" @click="submitReply">发表回复</a-button>
                    </div>
                  </div>
                </div>
              </article>
            </a-list-item>
          </a-list>
          <a-empty v-else description="还没有评论" />
          <div v-if="comments.count" class="pagination-wrap" aria-label="评论分页"><a-pagination :total="comments.count" :current="page" :page-size="pageSize" simple @change="changePage" /></div>
          <!-- 评论框放在底部；未登录时只给登录入口，避免匿名提交后再被 401 打断。 -->
          <div class="comment-editor">
            <template v-if="auth.isLoggedIn">
              <a-alert v-if="commentFormError" type="error" class="comment-form-error" role="alert">{{ commentFormError }}</a-alert>
              <a-textarea
                v-model="commentText" :max-length="10000" :auto-size="{ minRows: 4, maxRows: 12 }"
                placeholder="友善表达，写下你的评论…" aria-label="评论正文"
              />
              <div class="comment-editor-actions">
                <a-button type="primary" :loading="commentSubmitting" @click="submitComment">发表评论</a-button>
              </div>
            </template>
            <p v-else class="comment-login-hint">
              <RouterLink :to="{ name: 'login', query: { redirect: route.fullPath } }">登录</RouterLink>
              后即可参与评论，还没有账号？<RouterLink :to="{ name: 'register', query: { redirect: route.fullPath } }">立即注册</RouterLink>
            </p>
          </div>
        </template>
      </a-card>
      <a-modal
        v-model:visible="deleteVisible" :ok-loading="deleting" ok-text="确认删除" cancel-text="再想想"
        title="删除帖子" :mask-closable="false" @ok="confirmDelete"
      >
        <p class="modal-text">删除后这篇帖子及其全部评论都无法恢复，确认继续吗？</p>
      </a-modal>
    </template>
  </div>
</template>
