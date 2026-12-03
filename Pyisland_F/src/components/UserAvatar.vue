<script setup>
import { computed } from 'vue'

// 有头像时显示上传图片，否则沿用首字母占位，保持全站作者标识一致。
const props = defineProps({
  user: { type: Object, required: true },
  size: { type: Number, default: 40 },
})
const initial = computed(() => (props.user.username || '?').slice(0, 1).toUpperCase())
</script>

<template>
  <a-avatar :size="size" :image-url="user.avatar || undefined" class="author-avatar" :aria-label="`${user.username} 的头像`">
    {{ initial }}
  </a-avatar>
</template>
