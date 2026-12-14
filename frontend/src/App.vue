<script setup>
import { provideMaps } from './maps'
import TopBar from './layout/TopBar.vue'
const { catalog, error } = provideMaps()
</script>
<template>
  <TopBar />
  <main v-if="error" role="alert">地图配置加载失败，{{ error }}</main>
  <main v-else-if="!catalog" role="status">正在加载地图配置…</main>
  <RouterView v-else :key="$route.fullPath" />
</template>
