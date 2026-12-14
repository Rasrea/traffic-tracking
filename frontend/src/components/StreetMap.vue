<script setup>
import { gridSize } from '../maps'
import { computed, ref } from 'vue'
import { streetLabels } from './streetLabels'
const selected = defineModel('selected', { default: null })
const hover = ref(null)
const active = computed(() => hover.value ?? selected.value)
const labels = computed(() => (props.compact ? [] : streetLabels(street.value, props.result)))
const current = computed(() => labels.value[active.value])
function toggle(i) {
  selected.value = selected.value === i ? null : i
  hover.value = null
}
const props = defineProps({ network: Object, result: Object, compact: Boolean })
const street = computed(() => props.network.streets)
const showFlow = ref(true)
const size = computed(() => gridSize(props.network.nodes))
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
const cellWidth = computed(() => street.value.width / size.value.columns)
const cellHeight = computed(() => street.value.height / size.value.rows)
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
    <div class="street-info" aria-live="polite" v-if="labels.length">
      <template v-if="current">
        <div>
          <strong>{{ active + 1 }} · {{ current.segment.name }}</strong>
          <small>
            {{ current.segment.meters.toFixed(1) }} m　预测代价
            {{ current.segment.weight.toFixed(3) }}　实际代价
            {{ current.segment.observed.toFixed(3) }}
          </small>
        </div>
        <button v-if="selected !== null" @click="toggle(selected)">查看全程</button>
      </template>
      <template v-else>点击蓝色路线或圆形序号查看街道，也可以从下方表格定位。</template>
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
        <polyline
          v-if="line && !compact"
          class="flow"
          :points="line"
          stroke="#fff"
          stroke-width="6"
          stroke-dasharray="22 90"
        />
      </g>
      <g
        v-if="current"
        fill="none"
        stroke-linecap="round"
        stroke-linejoin="round"
        pointer-events="none"
      >
        <polyline :points="current.points" stroke="white" stroke-width="50" />
        <polyline :points="current.points" stroke="#7922c2" stroke-width="35" />
      </g>
      <g
        v-for="(item, i) in labels"
        :key="'line' + i"
        class="street-target"
        @mouseenter="hover = i"
        @mouseleave="hover = null"
        @click="toggle(i)"
      >
        <title>
          {{ i + 1 }} · {{ item.segment.name }} · {{ item.segment.meters.toFixed(1) }} m
        </title>
        <polyline :points="item.points" fill="none" stroke="transparent" stroke-width="58" />
      </g>
      <g
        v-for="(item, i) in labels"
        :key="'badge' + i"
        class="street-target"
        role="button"
        tabindex="0"
        :aria-label="i + 1 + ' · ' + item.segment.name"
        :aria-pressed="selected === i"
        @mouseenter="hover = i"
        @mouseleave="hover = null"
        @click="toggle(i)"
        @keydown.enter.prevent="toggle(i)"
        @keydown.space.prevent="toggle(i)"
      >
        <line
          :x1="item.x"
          :y1="item.y"
          :x2="item.badge[0]"
          :y2="item.badge[1]"
          :stroke="active === i ? '#7922c2' : '#18449a'"
          stroke-width="7"
        />
        <circle
          :cx="item.badge[0]"
          :cy="item.badge[1]"
          r="48"
          stroke="white"
          stroke-width="8"
          :fill="active === i ? '#7922c2' : '#18449a'"
        />
        <text :x="item.badge[0]" :y="item.badge[1] + 19" fill="white" font-size="56">
          {{ i + 1 }}
        </text>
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
.flow {
  animation: travel 1.2s linear infinite;
}
@keyframes travel {
  to {
    stroke-dashoffset: -112;
  }
}
:global(.still .flow) {
  display: none;
}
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
.street-target {
  cursor: pointer;
}
.street-target:focus-visible circle {
  stroke: #fbb725;
  stroke-width: 13;
}
.street-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  margin-top: 10px;
  min-height: 68px;
  background: #f4f1fc;
  color: #503489;
  border-radius: 10px;
  font-size: 14px;
}
.street-info strong {
  font-size: 16px;
  color: #6322b5;
}
.street-info button {
  width: auto;
  flex: none;
  margin: 0;
  background: white;
  color: #6322b5;
}
</style>
