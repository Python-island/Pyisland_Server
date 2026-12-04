<script setup>
import { formatDate, formatRelativeTime } from '../utils/display'
import { IconEye, IconMessage } from '@arco-design/web-vue/es/icon'
import UserAvatar from './UserAvatar.vue'
import PostInteractions from './PostInteractions.vue'

// 只负责展示；筛选、分页和请求状态由上层页面管理。
defineProps({ posts: { type: Array, required: true } })

function applyInteraction(post, state) {
  // 服务端返回四项状态，直接合并即可保持计数与个人标记一致。
  Object.assign(post, state)
}
</script>

<template>
  <a-list class="post-list" :bordered="false">
    <a-list-item v-for="post in posts" :key="post.id" :class="{ 'is-pinned': post.is_pinned, 'is-featured': post.is_featured }">
      <article class="post-row">
        <RouterLink :to="{ name: 'user', params: { id: post.author.id } }"><UserAvatar :user="post.author" :size="42" /></RouterLink>
        <div class="post-summary">
          <div v-if="post.is_pinned || post.is_featured" class="post-flags">
            <a-tag v-if="post.is_pinned" color="arcoblue" size="small">置顶</a-tag>
            <a-tag v-if="post.is_featured" color="orange" size="small">精选</a-tag>
          </div>
          <h3><RouterLink :to="{ name: 'post', params: { id: post.id } }">{{ post.title }}</RouterLink></h3>
          <div v-if="post.tags?.length" class="post-tags" aria-label="帖子标签">
            <RouterLink v-for="tag in post.tags" :key="tag.id" class="post-tag" :to="{ name: 'home', query: { tag: tag.name } }">#{{ tag.name }}</RouterLink>
          </div>
          <div class="post-meta">
            <RouterLink :to="{ name: 'user', params: { id: post.author.id } }">{{ post.author.username }}</RouterLink>
            <RouterLink class="post-board" :to="{ name: 'board', params: { slug: post.board.slug } }">{{ post.board.name }}</RouterLink>
            <time :datetime="post.created_at" :title="formatDate(post.created_at)">{{ formatRelativeTime(post.created_at) }}</time>
            <PostInteractions :post="post" @change="(state) => applyInteraction(post, state)" />
          </div>
        </div>
        <div class="post-counts"><span><IconMessage aria-hidden="true" />{{ post.comment_count }} 条评论</span><span><IconEye aria-hidden="true" />{{ post.view_count }} 次浏览</span></div>
      </article>
    </a-list-item>
  </a-list>
</template>
