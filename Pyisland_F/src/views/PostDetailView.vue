<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getPost, getComments } from '../api/forum'
import { useAsyncResource } from '../composables/useAsyncResource'
import { formatDate, readPage } from '../utils/display'

const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id)
const page = computed(() => readPage(route.query.comments_page))
const pageSize = computed(() => readPage(route.query.page_size, 10, 50))
const { data: post, error, loading, reload } = useAsyncResource(id, getPost)
const commentParameters = computed(() => ({ id: id.value, page: page.value, pageSize: pageSize.value }))
// 帖子正文与评论分别请求，翻评论页不会重新加载正文，评论失败也不遮住帖子。
const { data: comments, error: commentError, loading: commentsLoading, reload: reloadComments } = useAsyncResource(commentParameters, getComments)

function changePage(nextPage) {
  router.push({ query: { ...route.query, comments_page: nextPage === 1 ? undefined : String(nextPage) } })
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
          <div v-if="post.is_pinned || post.is_featured" class="post-flags"><a-tag v-if="post.is_pinned" color="arcoblue">置顶</a-tag><a-tag v-if="post.is_featured" color="orange">精选</a-tag></div>
          <h1 class="post-title">{{ post.title }}</h1>
          <div class="post-meta detail-meta"><a-avatar :size="32" class="author-avatar" aria-hidden="true">{{ post.author.username.slice(0, 1).toUpperCase() }}</a-avatar><span>{{ post.author.username }}</span><time :datetime="post.created_at">{{ formatDate(post.created_at) }}</time><span>{{ post.view_count }} 次浏览</span></div>
          <!-- 先用插值按纯文本展示，自动转义 HTML；Markdown 消毒渲染在阶段 5 实现。 -->
          <div class="post-content">{{ post.content }}</div>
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
            <a-list-item v-for="comment in comments.results" :key="comment.id">
              <article class="comment-row">
                <a-avatar :size="36" class="author-avatar" aria-hidden="true">{{ comment.author.username.slice(0, 1).toUpperCase() }}</a-avatar>
                <div class="comment-body"><div class="post-meta"><strong>{{ comment.author.username }}</strong><time :datetime="comment.created_at">{{ formatDate(comment.created_at) }}</time><span>#{{ comment.id }}</span></div><p v-if="comment.parent_id" class="secondary reply-reference">回复评论 #{{ comment.parent_id }}</p><p class="comment-content">{{ comment.content }}</p></div>
              </article>
            </a-list-item>
          </a-list>
          <a-empty v-else description="还没有评论" />
          <div v-if="comments.count" class="pagination-wrap" aria-label="评论分页"><a-pagination :total="comments.count" :current="page" :page-size="pageSize" simple @change="changePage" /></div>
        </template>
      </a-card>
    </template>
  </div>
</template>
