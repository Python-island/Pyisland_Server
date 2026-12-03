// 所有业务请求复用同一 axios 实例；signal 用于路由切换时取消过期请求。
import api from './client'

export const getBoards = (page, signal) =>
  api.get('boards/', { params: { page, page_size: 20 }, signal }).then(({ data }) => data)

export const getBoard = (slug, signal) =>
  api.get(`boards/${encodeURIComponent(slug)}/`, { signal }).then(({ data }) => data)

export const getPosts = ({ board, q, author, page, pageSize }, signal) =>
  api.get('posts/', { params: { board: board || undefined, q: q || undefined, author: author || undefined, page, page_size: pageSize }, signal }).then(({ data }) => data)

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

export const createComment = (id, content) =>
  api.post(`posts/${encodeURIComponent(id)}/comments/`, { content }).then(({ data }) => data)
