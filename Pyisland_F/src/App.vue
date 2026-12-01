<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <header class="site-header">
    <div class="header-inner">
      <RouterLink class="brand" to="/" aria-label="Pyisland 论坛首页">
        <span class="brand-symbol" aria-hidden="true">P</span>
        <span>Pyisland <span class="brand-caption">论坛</span></span>
      </RouterLink>
      <el-tag type="info" effect="plain">开发阶段 0</el-tag>
    </div>
  </header>
  <main class="page-container">
    <RouterView />
  </main>
  <footer class="site-footer">Pyisland BBS · Django + Vue 3</footer>
</template>
