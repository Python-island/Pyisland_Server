<script setup>
// 点赞与收藏按钮共用；只负责触发切换并回传最新状态，不直接修改传入的帖子对象。
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import { IconHeart, IconHeartFill, IconStar, IconStarFill } from '@arco-design/web-vue/es/icon'
import { toggleFavorite, toggleLike } from '../api/forum'
import { useAuthStore } from '../stores/auth'

const props = defineProps({
  post: { type: Object, required: true },
  large: { type: Boolean, default: false },
})
const emit = defineEmits(['change'])
const auth = useAuthStore()
const router = useRouter()
const busy = ref('')

async function toggle(kind) {
  // 未登录先去登录页，并保留当前地址用于回跳。
  if (!auth.isLoggedIn) {
    Message.info('登录后可以点赞和收藏。')
    await router.push({ name: 'login', query: { redirect: router.currentRoute.value.fullPath } })
    return
  }
  if (busy.value) return
  busy.value = kind
  try {
    const state = kind === 'like' ? await toggleLike(props.post.id) : await toggleFavorite(props.post.id)
    emit('change', state)
    Message.success(kind === 'like'
      ? (state.is_liked ? '已点赞。' : '已取消点赞。')
      : (state.is_favorited ? '已收藏，可在“我的收藏”中查看。' : '已取消收藏。'))
  } catch (error) {
    // 401 的令牌过期由请求层尝试刷新；交互失败保留服务端或网络层的可读消息。
    Message.error(error.message)
  } finally {
    busy.value = ''
  }
}
</script>

<template>
  <div class="post-interactions" :class="{ 'is-large': large }" aria-label="帖子互动">
    <button
      type="button" class="reaction-button" :class="{ active: post.is_liked }"
      :aria-pressed="Boolean(post.is_liked)" :disabled="busy === 'like'" title="点赞"
      @click="toggle('like')"
    >
      <IconHeartFill v-if="post.is_liked" aria-hidden="true" />
      <IconHeart v-else aria-hidden="true" />
      <span>{{ post.like_count ?? 0 }}</span>
    </button>
    <button
      type="button" class="reaction-button" :class="{ active: post.is_favorited }"
      :aria-pressed="Boolean(post.is_favorited)" :disabled="busy === 'favorite'" title="收藏"
      @click="toggle('favorite')"
    >
      <IconStarFill v-if="post.is_favorited" aria-hidden="true" />
      <IconStar v-else aria-hidden="true" />
      <span>{{ post.favorite_count ?? 0 }}</span>
    </button>
  </div>
</template>
