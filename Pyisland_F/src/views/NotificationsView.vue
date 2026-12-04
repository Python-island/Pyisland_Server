<script setup>
// 通知页：分页读取本人的通知，单条或全部标记已读，并同步导航栏未读数。
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import { getNotifications, markAllNotificationsRead, markNotificationRead } from '../api/forum'
import { useAsyncResource } from '../composables/useAsyncResource'
import { useNotificationStore } from '../stores/notifications'
import { formatDate, formatRelativeTime, readPage } from '../utils/display'
import UserAvatar from '../components/UserAvatar.vue'

const route = useRoute()
const router = useRouter()
const notifications = useNotificationStore()
const page = computed(() => readPage(route.query.page))
const pageSize = 15
const parameters = computed(() => ({ page: page.value, pageSize }))
const { data, error, loading, reload } = useAsyncResource(parameters, getNotifications)

function changePage(nextPage) {
  router.push({ query: { ...route.query, page: nextPage === 1 ? undefined : String(nextPage) } })
}

function actionText(notification) {
  return notification.kind === 'comment' ? '评论了你的帖子' : '赞了你的帖子'
}

async function markRead(notification) {
  if (notification.is_read) return
  try {
    const result = await markNotificationRead(notification.id)
    notification.is_read = true
    notifications.setCount(result.unread_count)
  } catch (requestError) {
    Message.error(requestError.message)
  }
}

async function markAllRead() {
  try {
    const result = await markAllNotificationsRead()
    data.value?.results.forEach((item) => { item.is_read = true })
    notifications.setCount(0)
    Message.success(result.marked ? `已将 ${result.marked} 条通知标为已读。` : '没有未读通知。')
  } catch (requestError) {
    Message.error(requestError.message)
  }
}
</script>

<template>
  <div class="notifications-container">
    <a-breadcrumb class="breadcrumbs">
      <a-breadcrumb-item><RouterLink to="/">社区首页</RouterLink></a-breadcrumb-item>
      <a-breadcrumb-item>通知</a-breadcrumb-item>
    </a-breadcrumb>
    <a-card class="content-card notifications-card">
      <template #title>
        <div class="feed-heading">
          <h2>通知</h2>
          <a-button v-if="notifications.unread > 0" size="small" @click="markAllRead">全部已读</a-button>
        </div>
      </template>
      <div v-if="loading" class="skeleton-panel" role="status" aria-label="正在加载通知"><div v-for="row in 4" :key="row" class="skeleton-row" /></div>
      <div v-else-if="error" class="error-panel">
        <a-alert type="error" title="通知暂时无法加载">{{ error.message }}</a-alert>
        <div class="actions"><a-button @click="reload">重新加载</a-button><a-button v-if="page > 1" @click="changePage(1)">回到第一页</a-button><RouterLink to="/">返回社区首页</RouterLink></div>
      </div>
      <template v-else-if="data">
        <a-list v-if="data.results.length" class="notification-list" :bordered="false">
          <a-list-item v-for="item in data.results" :key="item.id">
            <article class="notification-row" :class="{ unread: !item.is_read }">
              <span class="unread-dot" :class="{ visible: !item.is_read }" aria-hidden="true" />
              <RouterLink :to="{ name: 'user', params: { id: item.actor.id } }"><UserAvatar :user="item.actor" :size="36" /></RouterLink>
              <div class="notification-body">
                <p class="notification-text">
                  <RouterLink :to="{ name: 'user', params: { id: item.actor.id } }"><strong>{{ item.actor.username }}</strong></RouterLink>
                  {{ actionText(item) }}
                  <RouterLink :to="{ name: 'post', params: { id: item.post_id } }" @click="markRead(item)">{{ item.post_title }}</RouterLink>
                </p>
                <p v-if="item.comment_excerpt" class="notification-excerpt">“{{ item.comment_excerpt }}”</p>
                <div class="post-meta notification-meta">
                  <time :datetime="item.created_at" :title="formatDate(item.created_at)">{{ formatRelativeTime(item.created_at) }}</time>
                  <a-button v-if="!item.is_read" size="mini" type="text" @click="markRead(item)">标为已读</a-button>
                </div>
              </div>
            </article>
          </a-list-item>
        </a-list>
        <a-empty v-else description="还没有通知" />
        <div v-if="data.count" class="pagination-wrap" aria-label="通知分页">
          <a-pagination :total="data.count" :current="page" :page-size="pageSize" simple @change="changePage" />
        </div>
      </template>
    </a-card>
  </div>
</template>
