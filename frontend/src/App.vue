<script setup>
import Sidebar from './layout/Sidebar.vue'
</script>
<template>
  <Sidebar />
  <RouterView :key="$route.fullPath" />
</template>
