<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getUser, getUserComments, getPosts } from '../api/forum'
import { useAsyncResource } from '../composables/useAsyncResource'
import { formatDate, formatRelativeTime, readPage } from '../utils/display'
import PostList from '../components/PostList.vue'
import UserAvatar from '../components/UserAvatar.vue'

// 个人主页只读取公开资料、本人帖子和评论；邮箱等账号信息不会出现在这里。
const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id)
const postsPage = computed(() => readPage(route.query.posts_page))
const commentsPage = computed(() => readPage(route.query.comments_page))
const pageSize = 10

const { data: user, error, loading, reload } = useAsyncResource(id, getUser)
const postParameters = computed(() => ({ author: id.value, page: postsPage.value, pageSize }))
const { data: posts, error: postsError, loading: postsLoading, reload: reloadPosts } = useAsyncResource(postParameters, getPosts)
const commentParameters = computed(() => ({ id: id.value, page: commentsPage.value, pageSize }))
const { data: comments, error: commentsError, loading: commentsLoading, reload: reloadComments } = useAsyncResource(commentParameters, getUserComments)

function changePostsPage(nextPage) {
  router.push({ query: { ...route.query, posts_page: nextPage === 1 ? undefined : String(nextPage) } })
}

function changeCommentsPage(nextPage) {
  router.push({ query: { ...route.query, comments_page: nextPage === 1 ? undefined : String(nextPage) } })
}
</script>

<template>
  <div class="profile-container">
    <div v-if="loading" class="skeleton-panel" role="status" aria-label="正在加载用户资料"><div v-for="row in 2" :key="row" class="skeleton-row" /></div>
    <a-card v-else-if="error" class="content-card error-panel">
      <a-alert type="error" :title="error.response?.status === 404 ? '用户不存在或已停用' : '用户资料暂时无法加载'">{{ error.message }}</a-alert>
      <div class="actions"><a-button @click="reload">重新加载</a-button><RouterLink to="/">返回社区首页</RouterLink></div>
    </a-card>
    <template v-else-if="user">
      <a-card class="content-card profile-card">
        <div class="profile-heading">
          <UserAvatar :user="user" :size="72" />
          <div class="profile-copy">
            <h1>{{ user.username }}</h1>
            <p class="secondary">加入于 {{ formatDate(user.date_joined) }} · {{ user.post_count }} 篇帖子 · {{ user.comment_count }} 条评论</p>
            <p class="profile-bio">{{ user.bio || '这个人还没有写个人简介。' }}</p>
          </div>
        </div>
      </a-card>

      <a-card class="content-card profile-section">
        <template #title><div class="feed-heading"><h2>发布的帖子</h2><span v-if="posts" class="secondary">{{ posts.count }} 篇</span></div></template>
        <div v-if="postsLoading" class="skeleton-panel" role="status" aria-label="正在加载帖子"><div v-for="row in 3" :key="row" class="skeleton-row" /></div>
        <div v-else-if="postsError" class="error-panel">
          <a-alert type="error" title="帖子暂时无法加载">{{ postsError.message }}</a-alert>
          <div class="actions"><a-button @click="reloadPosts">重试</a-button><a-button v-if="postsPage > 1" @click="changePostsPage(1)">回到第一页</a-button></div>
        </div>
        <template v-else-if="posts">
          <PostList v-if="posts.results.length" :posts="posts.results" />
          <a-empty v-else description="还没有发布过帖子" />
          <div v-if="posts.count" class="pagination-wrap" aria-label="用户帖子分页"><a-pagination :total="posts.count" :current="postsPage" :page-size="pageSize" simple @change="changePostsPage" /></div>
        </template>
      </a-card>

      <a-card class="content-card profile-section">
        <template #title><div class="feed-heading"><h2>发表的评论</h2><span v-if="comments" class="secondary">{{ comments.count }} 条</span></div></template>
        <div v-if="commentsLoading" class="skeleton-panel" role="status" aria-label="正在加载评论"><div v-for="row in 3" :key="row" class="skeleton-row" /></div>
        <div v-else-if="commentsError" class="error-panel">
          <a-alert type="error" title="评论暂时无法加载">{{ commentsError.message }}</a-alert>
          <div class="actions"><a-button @click="reloadComments">重试</a-button><a-button v-if="commentsPage > 1" @click="changeCommentsPage(1)">回到第一页</a-button></div>
        </div>
        <template v-else-if="comments">
          <a-list v-if="comments.results.length" class="user-comment-list" :bordered="false">
            <a-list-item v-for="comment in comments.results" :key="comment.id">
              <article class="user-comment">
                <p class="user-comment-text">{{ comment.content }}</p>
                <div class="post-meta">
                  评论于 <RouterLink :to="{ name: 'post', params: { id: comment.post_id } }">{{ comment.post_title }}</RouterLink>
                  <time :datetime="comment.created_at" :title="formatDate(comment.created_at)">{{ formatRelativeTime(comment.created_at) }}</time>
                </div>
              </article>
            </a-list-item>
          </a-list>
          <a-empty v-else description="还没有发表过评论" />
          <div v-if="comments.count" class="pagination-wrap" aria-label="用户评论分页"><a-pagination :total="comments.count" :current="commentsPage" :page-size="pageSize" simple @change="changeCommentsPage" /></div>
        </template>
      </a-card>
    </template>
  </div>
</template>
