<script setup>
import { computed, ref } from 'vue'
const props = defineProps({ report: Object, ranking: Array })
const site = defineModel({ type: String, required: true })
const visible = ref(props.ranking.map((r) => r.id))
const lines = computed(() => [
  { name: '观测', color: '#152c48', values: props.report.observations[site.value] },
  ...props.ranking
    .filter((r) => visible.value.includes(r.id))
    .map((r) => ({ ...r, values: r.series[site.value] })),
])
const ceiling = computed(() =>
  Math.max(1, Math.ceil(Math.max(...lines.value.flatMap((l) => l.values)) / 2) * 2),
)
const ticks = computed(() =>
  props.report.times.map((time, i) => ({ time, i })).filter(({ i }) => i % 12 === 0 || i === 47),
)
const x = (i) => 54 + (600 * i) / (props.report.times.length - 1)
const y = (value) => 230 - (200 * value) / ceiling.value
const points = (values) => values.map((v, i) => x(i) + ',' + y(v)).join(' ')
</script>
<template>
  <article>
    <h2>单个区域预测与实际流量对比</h2>
    <label>
      区域编号 · 全天流量（辆）
      <select v-model="site">
        <option v-for="(_, key) in report.observations" :value="key">{{ key }}</option>
      </select>
    </label>
    <div class="keys">
      ━ 观测
      <label v-for="r in ranking" :key="r.id" :style="{ color: r.color }">
        <input type="checkbox" v-model="visible" :value="r.id" :style="{ accentColor: r.color }" />
        {{ r.name }}
      </label>
    </div>
    <svg viewBox="0 0 710 275" aria-label="各时段流量折线图">
      <g v-for="v in [0, ceiling / 2, ceiling]">
        <text x="25" :y="y(v) + 5">{{ v }}</text>
        <line x1="54" x2="654" :y1="y(v)" :y2="y(v)" stroke="#cfdae7" />
      </g>
      <text v-for="tick in ticks" :x="x(tick.i)" y="257">{{ tick.time }}</text>
      <g v-for="(line, j) in lines" :key="site + line.name" class="series">
        <polyline
          :points="points(line.values)"
          fill="none"
          :stroke="line.color"
          :stroke-width="j ? 2 : 4"
          :stroke-dasharray="j ? '7 3' : null"
        />
        <circle v-for="(v, i) in line.values" :cx="x(i)" :cy="y(v)" r="2.5" :fill="line.color">
          <title>{{ line.name }} · {{ report.times[i] }} · {{ v.toFixed(2) }} 辆</title>
        </circle>
      </g>
    </svg>
    <details>
      <summary>查看逐时段数值</summary>
      <div class="scroll">
        <table>
          <thead>
            <tr>
              <th>时间</th>
              <th v-for="l in lines">{{ l.name }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(t, i) in report.times">
              <td>{{ t }}</td>
              <td v-for="l in lines">{{ l.values[i].toFixed(2) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </details>
  </article>
</template>
<style scoped>
.series {
  animation: reveal 0.75s ease-out;
}
@keyframes reveal {
  from {
    clip-path: inset(0 100% 0 0);
  }
  to {
    clip-path: inset(0);
  }
}
</style>
