<script setup>
import { computed } from 'vue'
import { renderMarkdown } from '../utils/markdown'

// 只在渲染后以 v-html 输出已消毒的 HTML，原始 Markdown 仍以纯文本存库。
const props = defineProps({ source: { type: String, default: '' } })
const html = computed(() => renderMarkdown(props.source))
</script>

<template>
  <div class="markdown-body" v-html="html" />
</template>
