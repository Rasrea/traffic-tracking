<script setup>
import { useMaps } from '../maps'
const { region, regions } = useMaps()
</script>
<template>
  <label>
    道路地图
    <select v-model="region" aria-label="地理分布">
      <option v-for="(name, id) in regions" :key="id" :value="id">{{ name }}</option>
      <option value="grid">原始网格（对照）</option>
    </select>
  </label>
</template>
