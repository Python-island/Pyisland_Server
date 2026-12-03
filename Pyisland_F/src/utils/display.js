// 展示和路由参数工具，不额外依赖日期或状态管理库。
const dateFormatter = new Intl.DateTimeFormat('zh-CN', {
  year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false,
})

export function formatDate(value) {
  return dateFormatter.format(new Date(value))
}

const relativeFormatter = new Intl.RelativeTimeFormat('zh-CN', { numeric: 'auto' })
const MINUTE = 60 * 1000
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

// 列表用相对时间降低阅读负担；超过一周或未来时间回退到完整日期。
export function formatRelativeTime(value) {
  const time = new Date(value).getTime()
  if (Number.isNaN(time)) return ''
  const diff = Date.now() - time
  if (diff < MINUTE) return '刚刚'
  if (diff < HOUR) return relativeFormatter.format(-Math.floor(diff / MINUTE), 'minute')
  if (diff < DAY) return relativeFormatter.format(-Math.floor(diff / HOUR), 'hour')
  if (diff < 7 * DAY) return relativeFormatter.format(-Math.floor(diff / DAY), 'day')
  return formatDate(value)
}

export function readPage(value, fallback = 1, maximum = Number.MAX_SAFE_INTEGER) {
  // 数组、小数、负数和超大数均不作为有效页码，避免把异常参数传给分页组件。
  if (typeof value !== 'string' || !/^[1-9]\d*$/.test(value)) return fallback
  const number = Number(value)
  return Number.isSafeInteger(number) ? Math.min(number, maximum) : fallback
}
