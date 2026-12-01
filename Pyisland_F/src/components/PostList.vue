<script setup>
import { formatDate } from '../utils/display'
import { IconEye, IconMessage } from '@arco-design/web-vue/es/icon'

// 只负责展示；筛选、分页和请求状态由上层页面管理。
defineProps({ posts: { type: Array, required: true } })
</script>

<template>
  <a-list class="post-list" :bordered="false">
    <a-list-item v-for="post in posts" :key="post.id">
      <article class="post-row">
        <a-avatar :size="42" class="author-avatar" aria-hidden="true">{{ post.author.username.slice(0, 1).toUpperCase() }}</a-avatar>
        <div class="post-summary">
          <div v-if="post.is_pinned || post.is_featured" class="post-flags">
            <a-tag v-if="post.is_pinned" color="arcoblue" size="small">置顶</a-tag>
            <a-tag v-if="post.is_featured" color="orange" size="small">精选</a-tag>
          </div>
          <h3><RouterLink :to="{ name: 'post', params: { id: post.id } }">{{ post.title }}</RouterLink></h3>
          <div class="post-meta">
            <span>{{ post.author.username }}</span>
            <RouterLink class="post-board" :to="{ name: 'board', params: { slug: post.board.slug } }">{{ post.board.name }}</RouterLink>
            <time :datetime="post.created_at">{{ formatDate(post.created_at) }}</time>
          </div>
        </div>
        <div class="post-counts"><span><IconMessage aria-hidden="true" />{{ post.comment_count }} 条评论</span><span><IconEye aria-hidden="true" />{{ post.view_count }} 次浏览</span></div>
      </article>
    </a-list-item>
  </a-list>
</template>
