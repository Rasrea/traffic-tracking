<script setup>
import { computed, ref } from 'vue'
const props = defineProps({ network: Object, result: Object, compact: Boolean })
const street = computed(() => props.network.streets)
const showFlow = ref(true)
const peak = computed(() => Math.max(1, ...Object.values(props.result.flows)))
const links = computed(() =>
  street.value.links
    .map(([u, v]) => 'M' + street.value.points[u] + 'L' + street.value.points[v])
    .join(''),
)
const line = computed(() =>
  props.result.path.map((i) => street.value.points[i].join(',')).join(' '),
)
const markers = computed(() =>
  props.result.start === props.result.end
    ? [[props.result.start, '起终']]
    : [
        [props.result.start, '起'],
        [props.result.end, '终'],
      ],
)
const cellWidth = computed(() => street.value.width / 5)
const cellHeight = computed(() => street.value.height / 15)
</script>

<template>
  <div class="street">
    <div class="caption" v-if="!compact">
      <label>
        <input type="checkbox" v-model="showFlow" />
        显示近似流量分布
      </label>
      <small>↑ 北　·　{{ street.date.slice(0, 7) }} OSM 路网</small>
    </div>
    <svg
      :viewBox="[-75, -75, street.width + 150, street.height + 150].join(' ')"
      :aria-label="network.regions[street.region] + ' 道路路线'"
    >
      <rect :width="street.width" :height="street.height" fill="#e9eff1" />
      <g v-if="showFlow">
        <g
          v-for="(n, id) in network.nodes"
          :key="id"
          :transform="'translate(' + [n.col * cellWidth, n.row * cellHeight] + ')'"
        >
          <title>区域 {{ id }} · 映射预测 {{ result.flows[id] }} 辆</title>
          <rect
            :width="cellWidth"
            :height="cellHeight"
            fill="#ef8e26"
            :fill-opacity="0.58 * Math.sqrt(result.flows[id] / peak)"
            stroke="white"
            stroke-width="2"
          />
          <text
            v-if="!compact"
            :x="cellWidth / 2"
            :y="cellHeight / 2 + 16"
            font-size="45"
            fill="#37516a"
          >
            {{ id }}
          </text>
        </g>
      </g>
      <g pointer-events="none" fill="none" stroke-linecap="round" stroke-linejoin="round">
        <path :d="links" stroke="#667d8e" stroke-opacity=".56" stroke-width="5" />
        <polyline :points="line" stroke="white" stroke-width="32" />
        <polyline :points="line" stroke="#2356d5" stroke-width="19" />
      </g>
      <g
        v-for="[id, label] in markers"
        :key="id"
        :transform="'translate(' + street.points[street.anchors[id]] + ')'"
      >
        <circle
          r="61"
          stroke="white"
          stroke-width="9"
          :fill="label === '终' ? '#b54332' : '#087768'"
        />
        <text y="18" font-size="50" fill="white">{{ label }}</text>
      </g>
    </svg>
    <small>
      道路 ©
      <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">
        OpenStreetMap 贡献者
      </a>
      · ODbL　/　流量为假设映射
    </small>
  </div>
</template>
<style scoped>
.caption {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  margin-top: 16px;
}
.caption label,
.caption input {
  width: auto;
  margin: 0 6px 0 0;
}
svg {
  background: #f5f8fb;
  max-height: 610px;
  margin: 8px 0;
}
</style>
