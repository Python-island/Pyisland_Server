// 所有业务请求复用同一 axios 实例；signal 用于路由切换时取消过期请求。
import api from './client'

export const getBoards = (page, signal) =>
  api.get('boards/', { params: { page, page_size: 20 }, signal }).then(({ data }) => data)

export const getBoard = (slug, signal) =>
  api.get(`boards/${encodeURIComponent(slug)}/`, { signal }).then(({ data }) => data)

export const getPosts = ({ board, page, pageSize }, signal) =>
  api.get('posts/', { params: { board: board || undefined, page, page_size: pageSize }, signal }).then(({ data }) => data)

export const getPost = (id, signal) =>
  api.get(`posts/${encodeURIComponent(id)}/`, { signal }).then(({ data }) => data)

export const getComments = ({ id, page, pageSize }, signal) =>
  api.get(`posts/${encodeURIComponent(id)}/comments/`, { params: { page, page_size: pageSize }, signal }).then(({ data }) => data)
