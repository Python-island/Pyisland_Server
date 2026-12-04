<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getBoards, getTags } from '../api/forum'
import { useAsyncResource } from '../composables/useAsyncResource'
import { readPage } from '../utils/display'
import { IconApps, IconBook, IconCompass } from '@arco-design/web-vue/es/icon'

const route = useRoute()
const router = useRouter()
const page = computed(() => readPage(route.query.boards_page))
const { data, error, loading, reload } = useAsyncResource(page, getBoards)
// 标签与板块相互独立加载，标签失败不影响板块导航。
const { data: tags, error: tagError, loading: tagLoading, reload: reloadTags } = useAsyncResource(null, () => getTags())

function tagTarget(name) {
  // 标签是跨板块的主题入口，统一回到社区首页并按标签筛选。
  return { name: 'home', query: { tag: name } }
}

function boardTarget(slug) {
  // 切换板块时回到帖子第一页，保留板块导航所在页及当前页长。
  return {
    name: slug ? 'board' : 'home', params: slug ? { slug } : {},
    query: { boards_page: route.query.boards_page, page_size: route.query.page_size },
  }
}

function changePage(nextPage) {
  router.push({ query: { ...route.query, boards_page: nextPage === 1 ? undefined : String(nextPage) } })
}
</script>

<template>
  <aside class="board-sidebar" aria-label="社区板块">
    <a-card class="sidebar-card" title="社区板块">
      <RouterLink class="board-link all-posts" :class="{ selected: route.name === 'home' }" :to="boardTarget()">
        <span class="board-label"><IconCompass aria-hidden="true" />全部讨论</span>
      </RouterLink>
      <div v-if="loading" class="sidebar-loading"><a-spin :loading="true" tip="加载板块" /></div>
      <div v-else-if="error" class="inline-error" role="alert">
        <p>板块暂时无法加载</p>
        <p class="secondary">{{ error.message }}</p>
        <a-button size="small" @click="page > 1 ? changePage(1) : reload()">{{ page > 1 ? '回到第一页' : '重试' }}</a-button>
      </div>
      <template v-else-if="data">
        <nav v-if="data.results.length" aria-label="选择板块">
          <RouterLink
            v-for="board in data.results" :key="board.id" :to="boardTarget(board.slug)"
            class="board-link" :class="{ selected: route.params.slug === board.slug }"
            :aria-current="route.params.slug === board.slug ? 'page' : undefined"
          >
            <span class="board-label"><IconApps aria-hidden="true" /><span>{{ board.name }}</span></span><span class="board-count">{{ board.post_count }}</span>
          </RouterLink>
        </nav>
        <a-empty v-else description="还没有板块" />
        <a-pagination v-if="data.count > 20" :total="data.count" :current="page" :page-size="20" simple size="small" @change="changePage" />
      </template>
    </a-card>
    <a-card class="sidebar-card sidebar-tags" title="热门标签">
      <div v-if="tagLoading" class="sidebar-loading"><a-spin :loading="true" tip="加载标签" /></div>
      <div v-else-if="tagError" class="inline-error" role="alert">
        <p>标签暂时无法加载</p>
        <a-button size="small" @click="reloadTags">重试</a-button>
      </div>
      <div v-else-if="tags?.results?.length" class="tag-cloud">
        <RouterLink v-for="tag in tags.results" :key="tag.id" class="tag-chip" :to="tagTarget(tag.name)">
          #{{ tag.name }}<span>{{ tag.post_count }}</span>
        </RouterLink>
      </div>
      <a-empty v-else description="还没有标签" />
    </a-card>
    <div class="community-note"><span class="community-note-icon" aria-hidden="true"><IconBook /></span><h2>一起交流，共同成长</h2><p>分享学习中的收获，也欢迎提出你的疑问。友善表达，尊重彼此。</p></div>
  </aside>
</template>
