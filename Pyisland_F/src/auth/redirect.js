// 仅允许站内页面回跳，拒绝协议相对地址、反斜杠和再次回到认证页的循环。
export function safeReturnPath(value) {
  if (typeof value !== 'string' || !value.startsWith('/') || value.startsWith('//') || /[\\\u0000-\u001f]/.test(value)) return '/'
  try {
    const url = new URL(value, 'https://pyisland.invalid')
    if (url.origin !== 'https://pyisland.invalid' || /^\/(login|register)\/?$/.test(url.pathname)) return '/'
    return `${url.pathname}${url.search}${url.hash}`
  } catch { return '/' }
}
