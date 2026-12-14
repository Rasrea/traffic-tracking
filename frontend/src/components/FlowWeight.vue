<script setup>
const inflowPercent = defineModel({ type: Number, required: true })
</script>
<template>
  <label>
    流入 {{ inflowPercent }}%
    <span>流出 {{ 100 - inflowPercent }}%</span>
    <input
      type="range"
      aria-label="流入权重"
      min="0"
      max="100"
      step="1"
      v-model.number="inflowPercent"
    />
    <small>加权流量 = 流入量 × {{ inflowPercent }}% + 流出量 × {{ 100 - inflowPercent }}%</small>
  </label>
</template>
