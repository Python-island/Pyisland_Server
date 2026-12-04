<script setup>
// 我的收藏：复用帖子列表和公开筛选接口，只读取当前登录用户收藏的内容。
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getPosts } from '../api/forum'
import { useAsyncResource } from '../composables/useAsyncResource'
import { readPage } from '../utils/display'
import PostList from '../components/PostList.vue'

const route = useRoute()
const router = useRouter()
const page = computed(() => readPage(route.query.page))
const pageSize = computed(() => readPage(route.query.page_size, 10, 50))
const parameters = computed(() => ({ favorited: true, page: page.value, pageSize: pageSize.value }))
const { data, error, loading, reload } = useAsyncResource(parameters, getPosts)

function changePage(nextPage) {
  // 页码只存在网址中，刷新和浏览器前进后退都能恢复同一列表。
  router.push({ query: { ...route.query, page: nextPage === 1 ? undefined : String(nextPage) } })
}
</script>

<template>
  <div class="favorites-container">
    <a-breadcrumb class="breadcrumbs">
      <a-breadcrumb-item><RouterLink to="/">社区首页</RouterLink></a-breadcrumb-item>
      <a-breadcrumb-item>我的收藏</a-breadcrumb-item>
    </a-breadcrumb>
    <a-card class="content-card favorites-card">
      <template #title>
        <div class="feed-heading"><h2>我的收藏</h2><span v-if="data" class="secondary">共 {{ data.count }} 篇</span></div>
      </template>
      <div v-if="loading" class="skeleton-panel" role="status" aria-label="正在加载收藏"><div v-for="row in 4" :key="row" class="skeleton-row" /></div>
      <div v-else-if="error" class="error-panel">
        <a-alert type="error" title="收藏暂时无法加载">{{ error.message }}</a-alert>
        <div class="actions"><a-button @click="reload">重新加载</a-button><a-button v-if="page > 1" @click="changePage(1)">回到第一页</a-button><RouterLink to="/">返回社区首页</RouterLink></div>
      </div>
      <template v-else-if="data">
        <PostList v-if="data.results.length" :posts="data.results" />
        <a-empty v-else description="还没有收藏任何帖子，在帖子里点星标即可收藏" />
        <div v-if="data.count" class="pagination-wrap" aria-label="收藏分页">
          <a-pagination :total="data.count" :current="page" :page-size="pageSize" simple @change="changePage" />
        </div>
      </template>
    </a-card>
  </div>
</template>
