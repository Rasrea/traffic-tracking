<script setup>
import { ref, computed } from 'vue'
const props = defineProps({ ranking: Array, metric: String, times: Array })
const hidden = ref([])
const lines = computed(() =>
  props.ranking
    .filter((r) => !hidden.value.includes(r.id))
    .map((r) => ({ ...r, values: r.slots.map((s) => s[props.metric]) })),
)
const ceiling = computed(() =>
  Math.max(1, Math.ceil(Math.max(...lines.value.flatMap((l) => l.values)) / 4) * 4),
)
const x = (i) => 64 + (510 * i) / Math.max(1, props.times.length - 1)
const y = (v) => 230 - (200 * v) / ceiling.value
const tick = ref(null)
</script>
<template>
  <article>
    <h2>全天误差变化曲线</h2>
    <small>
      按 UTC 时刻汇总所有日期 · {{ metric.toUpperCase() }}（{{ metric === 'mse' ? '辆²' : '辆' }}）
    </small>
    <div class="keys">
      <label v-for="r in ranking" :key="r.id" :style="{ color: r.color }">
        <input
          type="checkbox"
          :checked="!hidden.includes(r.id)"
          @change="
            hidden = hidden.includes(r.id) ? hidden.filter((id) => id !== r.id) : [...hidden, r.id]
          "
          :style="{ accentColor: r.color }"
        />
        {{ r.name }}
      </label>
    </div>
    <svg viewBox="0 0 610 275" aria-label="全天误差变化曲线" @mouseleave="tick = null">
      <g v-for="i in [0, 1, 2, 3, 4]">
        <text x="30" :y="y((i * ceiling) / 4) + 5">{{ (i * ceiling) / 4 }}</text>
        <line
          x1="64"
          x2="574"
          :y1="y((i * ceiling) / 4)"
          :y2="y((i * ceiling) / 4)"
          stroke="#ccd8e4"
        />
      </g>
      <polyline
        v-for="line in lines"
        :points="line.values.map((v, i) => [x(i), y(v)].join(',')).join(' ')"
        :stroke="line.color"
        fill="none"
        stroke-width="2.6"
        stroke-linejoin="round"
      />
      <line
        v-if="tick !== null"
        :x1="x(tick)"
        :x2="x(tick)"
        y1="20"
        y2="230"
        stroke="#19243a"
        stroke-dasharray="5 4"
      />
      <g v-for="(time, i) in times">
        <text v-if="i % 12 === 0 || i === times.length - 1" :x="x(i)" y="258">{{ time }}</text>
        <rect
          :x="x(i) - 6"
          y="10"
          width="12"
          height="230"
          fill="transparent"
          @mouseenter="tick = i"
          @click="tick = i"
        />
      </g>
    </svg>
    <small v-if="!lines.length">请勾选需要对比的算法。</small>
    <small v-else-if="tick !== null">
      {{ times[tick] }} ·
      {{ lines.map((l) => l.name + ' ' + l.values[tick].toFixed(2)).join(' / ') }}
    </small>
    <small v-else>勾选算法进行对比，指向曲线查看同一时刻的误差。</small>
  </article>
</template>
