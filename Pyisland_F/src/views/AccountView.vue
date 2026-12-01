<script setup>
import { RouterLink } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { formatDate } from '../utils/display'

// 本阶段只读取本人资料，资料编辑与头像上传按计划在阶段 5 实现。
const auth = useAuthStore()
</script>

<template>
  <section class="account-layout">
    <p class="eyebrow">MY ACCOUNT</p>
    <h1>我的账号</h1>
    <a-card v-if="auth.user" class="content-card">
      <div class="account-heading">
        <a-avatar :size="56" class="author-avatar">{{ auth.user.username.slice(0, 1).toUpperCase() }}</a-avatar>
        <div><h2>{{ auth.user.username }}</h2><p class="secondary">加入于 {{ formatDate(auth.user.date_joined) }}</p></div>
      </div>
      <dl class="account-details">
        <dt>邮箱</dt><dd>{{ auth.user.email || '尚未填写' }}</dd>
        <dt>个人简介</dt><dd>{{ auth.user.bio || '还没有写个人简介。' }}</dd>
      </dl>
      <RouterLink class="home-link" to="/">返回社区，看看大家在聊什么 →</RouterLink>
    </a-card>
  </section>
</template>
