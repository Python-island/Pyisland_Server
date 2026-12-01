<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <!-- 全站公共布局；具体页面由 RouterView 根据地址切换。 -->
  <header class="site-header">
    <div class="header-inner">
      <RouterLink class="brand" to="/" aria-label="Pyisland 论坛首页">
        <span class="brand-symbol" aria-hidden="true">P</span>
        <span>Pyisland <span class="brand-caption">论坛</span></span>
      </RouterLink>
      <nav class="header-nav" aria-label="主导航"><RouterLink to="/">社区首页</RouterLink></nav>
    </div>
  </header>
  <main class="page-container">
    <!-- 后续的板块、帖子详情等页面复用同一个导航和页脚。 -->
    <RouterView />
  </main>
  <footer class="site-footer"><span>Pyisland · 分享知识，连接彼此</span><RouterLink :to="{ name: 'status' }">服务状态</RouterLink></footer>
</template>
