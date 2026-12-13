<script setup>
import { computed } from 'vue'
const props = defineProps({ graph: Object, metric: String })
const selected = defineModel({ type: Number, required: true })
const byId = computed(() => Object.fromEntries(props.graph.nodes.map((n) => [n.id, n])))
const peak = computed(() => Math.max(1, ...props.graph.nodes.map((n) => n[props.metric])))
const x = (n) => 40 + 80 * n.column_id
const y = (n) => 30 + 60 * n.row_id
const light = (n) => 95 - 60 * Math.sqrt(n[props.metric] / peak.value)
const describe = (n) => '区域 ' + n.id + '，流入 ' + n.inflow + '，流出 ' + n.outflow
</script>
<template>
  <svg viewBox="0 0 400 900" aria-label="纽约出租车区域网格">
    <line
      v-for="[u, v] in graph.edges"
      :x1="x(byId[u])"
      :y1="y(byId[u])"
      :x2="x(byId[v])"
      :y2="y(byId[v])"
      stroke="#acc0d7"
      stroke-width="2"
    />
    <g
      v-for="n in graph.nodes"
      :key="n.id"
      :transform="'translate(' + x(n) + ' ' + y(n) + ')'"
      role="button"
      tabindex="0"
      :aria-label="describe(n)"
      @click="selected = n.id"
      @keydown.enter="selected = n.id"
      @keydown.space.prevent="selected = n.id"
    >
      <title>{{ describe(n) }}</title>
      <circle
        r="21"
        :fill="'hsl(215 75% ' + light(n) + '%)'"
        :stroke="n.id === selected ? '#e37514' : '#fff'"
        stroke-width="4"
      />
      <text dy=".35em" :fill="light(n) < 58 ? 'white' : '#102643'">{{ n.id }}</text>
    </g>
  </svg>
</template>
<style scoped>
g {
  cursor: pointer;
}
g:focus circle,
g:hover circle {
  stroke: #142c48;
  stroke-width: 3;
}
</style>
