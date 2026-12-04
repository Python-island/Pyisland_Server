// 所有业务请求复用同一 axios 实例；signal 用于路由切换时取消过期请求。
import api from './client'

export const getBoards = (page, signal) =>
  api.get('boards/', { params: { page, page_size: 20 }, signal }).then(({ data }) => data)

// 标签按使用次数排序；侧边栏只需要第一页，默认 10 条。
export const getTags = (signal) =>
  api.get('tags/', { signal }).then(({ data }) => data)

export const getBoard = (slug, signal) =>
  api.get(`boards/${encodeURIComponent(slug)}/`, { signal }).then(({ data }) => data)

export const getPosts = ({ board, q, tag, author, favorited, page, pageSize }, signal) =>
  api.get('posts/', { params: { board: board || undefined, q: q || undefined, tag: tag || undefined, author: author || undefined, favorited: favorited ? 1 : undefined, page, page_size: pageSize }, signal }).then(({ data }) => data)

export const getPost = (id, signal) =>
  api.get(`posts/${encodeURIComponent(id)}/`, { signal }).then(({ data }) => data)

export const getComments = ({ id, page, pageSize }, signal) =>
  api.get(`posts/${encodeURIComponent(id)}/comments/`, { params: { page, page_size: pageSize }, signal }).then(({ data }) => data)

// 个人主页复用公开用户接口；评论列表附带帖子标题，方便回到原讨论。
export const getUser = (id, signal) =>
  api.get(`users/${encodeURIComponent(id)}/`, { signal }).then(({ data }) => data)

export const getUserComments = ({ id, page, pageSize }, signal) =>
  api.get(`users/${encodeURIComponent(id)}/comments/`, { params: { page, page_size: pageSize }, signal }).then(({ data }) => data)

// 写接口复用同一实例，自动附带令牌；400 字段错误由页面逐项回显，拦截器不弹全局提示。
export const createPost = (payload) =>
  api.post('posts/', payload).then(({ data }) => data)

export const updatePost = (id, payload) =>
  api.patch(`posts/${encodeURIComponent(id)}/`, payload).then(({ data }) => data)

export const deletePost = (id) =>
  api.delete(`posts/${encodeURIComponent(id)}/`)

export const createComment = (id, content, parentId = null) =>
  api.post(`posts/${encodeURIComponent(id)}/comments/`, {
    content,
    // 顶级评论不传 parent_id，保持旧请求体兼容。
    ...(parentId ? { parent_id: parentId } : {}),
  }).then(({ data }) => data)

// 点赞与收藏都是切换语义，返回当前用户状态和最新计数，前端直接替换本地值。
export const toggleLike = (id) =>
  api.post(`posts/${encodeURIComponent(id)}/like/`).then(({ data }) => data)

export const toggleFavorite = (id) =>
  api.post(`posts/${encodeURIComponent(id)}/favorite/`).then(({ data }) => data)

// 通知接口全部要求登录；未读数轮询使用 quiet，避免网络抖动时反复弹出全局错误。
export const getNotifications = ({ page, pageSize }, signal) =>
  api.get('notifications/', { params: { page, page_size: pageSize }, signal }).then(({ data }) => data)

export const getUnreadNotificationCount = (signal) =>
  api.get('notifications/unread_count/', { signal, quiet: true }).then(({ data }) => data)

export const markNotificationRead = (id) =>
  api.post(`notifications/${encodeURIComponent(id)}/read/`).then(({ data }) => data)

export const markAllNotificationsRead = () =>
  api.post('notifications/read-all/').then(({ data }) => data)
