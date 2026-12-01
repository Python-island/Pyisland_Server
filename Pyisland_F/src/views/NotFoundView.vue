<template>
  <!-- 前端页面不存在时提供返回入口，与后端 API 的 404 提示区分。 -->
  <section class="welcome">
    <p class="eyebrow">404</p>
    <h1>这个页面不存在。</h1>
    <p class="intro">请检查地址，或返回首页继续。</p>
    <RouterLink class="home-link" to="/">返回首页</RouterLink>
  </section>
</template>
