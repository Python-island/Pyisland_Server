// 帖子正文的 Markdown 渲染：先关闭原始 HTML，再用 DOMPurify 消毒输出。
import MarkdownIt from 'markdown-it'
import DOMPurify from 'dompurify'

const markdown = new MarkdownIt({
  // html: false 会把原文中的标签转义成文本，避免执行用户提交的 HTML。
  html: false,
  linkify: true,
  breaks: true,
})

// 只保留标准 Markdown 产出的 HTML 元素；脚本、事件属性和危险链接由默认策略过滤。
export function renderMarkdown(source) {
  return DOMPurify.sanitize(markdown.render(source || ''), { USE_PROFILES: { html: true } })
}
