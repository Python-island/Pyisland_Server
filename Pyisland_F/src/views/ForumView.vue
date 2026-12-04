<script setup>
import { computed, ref, watch } from 'vue'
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
const keyword = computed(() => (typeof route.query.q === 'string' ? route.query.q.trim() : ''))
const tag = computed(() => (typeof route.query.tag === 'string' ? route.query.tag.trim() : ''))
const page = computed(() => readPage(route.query.page))
const pageSize = computed(() => readPage(route.query.page_size, 10, 50))
const parameters = computed(() => ({ board: slug.value, q: keyword.value, tag: tag.value, page: page.value, pageSize: pageSize.value }))
const { data, error, loading, reload } = useAsyncResource(parameters, async (params, signal) => {
  // 先确认板块存在，让不存在的板块与真实空板块具有不同的展示状态。
  const board = params.board ? await getBoard(params.board, signal) : null
  const posts = await getPosts(params, signal)
  return { board, posts }
})

const searchText = ref(keyword.value)
watch(keyword, (value) => { searchText.value = value })

const title = computed(() => keyword.value
  ? `搜索“${keyword.value}”`
  : tag.value
    ? `标签 #${tag.value}`
    : data.value?.board?.name || (slug.value ? '板块讨论' : '最新讨论'))

function submitSearch() {
  // 搜索从第一页开始；清空输入即回到当前板块的全部讨论。
  const value = searchText.value.trim()
  router.push({ query: { ...route.query, q: value || undefined, page: undefined } })
}

function changePage(nextPage) {
  // 网址是分页状态的唯一来源，刷新以及浏览器前进、后退都会触发正确请求。
  router.push({ query: { ...route.query, page: nextPage === 1 ? undefined : String(nextPage) } })
}
</script>

<template>
  <section class="forum-welcome">
    <div class="forum-welcome-copy">
      <p class="eyebrow"><span class="eyebrow-dot" aria-hidden="true"></span>此页面由Pyisland server提供支持</p>
      <h1>Eisland<span>27.0.3</span>正式发布,主进程低至18MB</h1>
      <p class="intro">Developed by JNTMTMTM</p>
      <div class="welcome-topics" aria-label="社区理念"><span>Pyisland</span><span>Cisland</span><span>Eisland</span></div>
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
      <a-breadcrumb v-else-if="tag" class="breadcrumbs">
        <a-breadcrumb-item><RouterLink to="/">社区首页</RouterLink></a-breadcrumb-item>
        <a-breadcrumb-item>{{ title }}</a-breadcrumb-item>
      </a-breadcrumb>
      <a-card class="feed-card">
        <template #title><div class="feed-heading"><h2>{{ title }}</h2><span v-if="data" class="secondary">共 {{ data.posts.count }} {{ keyword ? '个结果' : tag ? '篇讨论' : '个讨论' }}</span></div></template>
        <form class="feed-search" role="search" @submit.prevent="submitSearch">
          <a-input v-model="searchText" :max-length="100" allow-clear placeholder="搜索标题或正文" aria-label="搜索帖子" @clear="submitSearch" />
          <a-button html-type="submit" type="primary">搜索</a-button>
        </form>
        <p v-if="data?.board?.description" class="board-description">{{ data.board.description }}</p>
        <div v-if="loading" class="skeleton-panel" role="status" aria-label="正在加载讨论"><div v-for="row in 4" :key="row" class="skeleton-row" /></div>
        <div v-else-if="error" class="error-panel">
          <a-alert type="error" :title="error.response?.status === 404 ? '未找到这个板块或页码' : '讨论暂时无法加载'">{{ error.message }}</a-alert>
          <div class="actions"><a-button @click="reload">重新加载</a-button><a-button v-if="page > 1" @click="changePage(1)">回到第一页</a-button><RouterLink to="/">返回社区首页</RouterLink></div>
        </div>
        <template v-else-if="data">
          <PostList v-if="data.posts.results.length" :posts="data.posts.results" />
          <a-empty v-else :description="keyword ? `没有找到与“${keyword}”相关的讨论` : '这里还没有讨论，先看看其他板块吧'" />
          <div v-if="data.posts.count" class="pagination-wrap" aria-label="帖子分页">
            <a-pagination :total="data.posts.count" :current="page" :page-size="pageSize" simple @change="changePage" />
          </div>
        </template>
      </a-card>
    </section>
  </div>
</template>
