<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BoardSidebar from '../components/BoardSidebar.vue'
import PostList from '../components/PostList.vue'
import { getBoard, getPosts } from '../api/forum'
import { useAsyncResource } from '../composables/useAsyncResource'
import { readPage } from '../utils/display'
import CommunityArtwork from '../components/CommunityArtwork.vue'

const route = useRoute()
const router = useRouter()
const slug = computed(() => route.params.slug || '')
const page = computed(() => readPage(route.query.page))
const pageSize = computed(() => readPage(route.query.page_size, 10, 50))
const parameters = computed(() => ({ board: slug.value, page: page.value, pageSize: pageSize.value }))
const { data, error, loading, reload } = useAsyncResource(parameters, async (params, signal) => {
  // 先确认板块存在，让不存在的板块与真实空板块具有不同的展示状态。
  const board = params.board ? await getBoard(params.board, signal) : null
  const posts = await getPosts(params, signal)
  return { board, posts }
})

const title = computed(() => data.value?.board?.name || (slug.value ? '板块讨论' : '最新讨论'))

function changePage(nextPage) {
  // 网址是分页状态的唯一来源，刷新以及浏览器前进、后退都会触发正确请求。
  router.push({ query: { ...route.query, page: nextPage === 1 ? undefined : String(nextPage) } })
}
</script>

<template>
  <section class="forum-welcome">
    <div class="forum-welcome-copy">
      <p class="eyebrow"><span class="eyebrow-dot" aria-hidden="true"></span>PYISLAND COMMUNITY</p>
      <h1>让每一点<span>发现</span>，都有回应。</h1>
      <p class="intro">找到感兴趣的话题，和大家一起聊聊新的想法。</p>
      <div class="welcome-topics" aria-label="社区理念"><span>交流</span><span>分享</span><span>共同成长</span></div>
    </div>
    <CommunityArtwork />
  </section>
  <div class="forum-grid">
    <BoardSidebar />
    <section class="feed-column" :aria-label="title">
      <a-breadcrumb v-if="slug" class="breadcrumbs">
        <a-breadcrumb-item><RouterLink to="/">社区首页</RouterLink></a-breadcrumb-item>
        <a-breadcrumb-item>{{ title }}</a-breadcrumb-item>
      </a-breadcrumb>
      <a-card class="feed-card">
        <template #title><div class="feed-heading"><h2>{{ title }}</h2><span v-if="data" class="secondary">共 {{ data.posts.count }} 个讨论</span></div></template>
        <p v-if="data?.board?.description" class="board-description">{{ data.board.description }}</p>
        <div v-if="loading" class="loading-panel" role="status"><a-spin :loading="true" tip="正在加载讨论…" /></div>
        <div v-else-if="error" class="error-panel">
          <a-alert type="error" :title="error.response?.status === 404 ? '未找到这个板块或页码' : '讨论暂时无法加载'">{{ error.message }}</a-alert>
          <div class="actions"><a-button @click="reload">重新加载</a-button><a-button v-if="page > 1" @click="changePage(1)">回到第一页</a-button><RouterLink to="/">返回社区首页</RouterLink></div>
        </div>
        <template v-else-if="data">
          <PostList v-if="data.posts.results.length" :posts="data.posts.results" />
          <a-empty v-else description="这里还没有讨论，先看看其他板块吧" />
          <div v-if="data.posts.count" class="pagination-wrap" aria-label="帖子分页">
            <a-pagination :total="data.posts.count" :current="page" :page-size="pageSize" simple @change="changePage" />
          </div>
        </template>
      </a-card>
    </section>
  </div>
</template>
