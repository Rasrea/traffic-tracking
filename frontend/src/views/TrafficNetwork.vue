<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import TrafficMap from '../components/TrafficMap.vue'
import { useRequest } from '../composables/useRequest'
import { getSnapshot } from '../api/traffic'
import { useMaps } from '../maps'
const { traffic, times, start } = useMaps()
const { time } = useRoute().query
const valid =
  /^\d{4}-\d{2}-\d{2}T([01]\d|2[0-3]):(00|30):00Z$/.test(time) &&
  time.slice(0, 10) >= traffic.firstDay &&
  time.slice(0, 10) <= traffic.lastDay &&
  times.includes(time.slice(11, 16))
const day = ref(valid ? time.slice(0, 10) : traffic.defaultDay)
const slot = ref(times.indexOf(valid ? time.slice(11, 16) : traffic.defaultTarget))
const metric = ref('inflow')
const selected = ref(Number(start))
const clock = computed(() => times[slot.value])
const { data: graph, error } = useRequest((signal) => getSnapshot(day.value, clock.value, signal))
const current = computed(() => graph.value.nodes.find((n) => n.id === selected.value))
const neighbors = computed(() =>
  graph.value.edges
    .filter((pair) => pair.includes(selected.value))
    .flat()
    .filter((id) => id !== selected.value),
)
</script>
<template>
  <main class="grid">
    <aside>
      <h2>区域流量</h2>
      <small>数据来源 · {{ traffic.name }}</small>
      <label>
        日期（UTC）
        <input type="date" :min="traffic.firstDay" :max="traffic.lastDay" v-model="day" />
      </label>
      <label>
        时刻（UTC）
        <b>{{ clock }}</b>
        <input type="range" min="0" :max="times.length - 1" v-model.number="slot" />
      </label>
      <label>
        按流量着色
        <select v-model="metric">
          <option value="inflow">流入</option>
          <option value="outflow">流出</option>
        </select>
      </label>
      <p v-if="error" role="alert">{{ error }}</p>
      <p v-else-if="!graph">正在读取全年数据…</p>
      <section v-else aria-live="polite">
        <p>
          区域 {{ selected }}　
          <small>相邻区域 {{ neighbors.join('、') }}</small>
        </p>
        流入
        <strong>{{ current.inflow }}</strong>
        　流出
        <strong>{{ current.outflow }}</strong>
        <p><small>每 30 分钟统计一次。连线表示区域相邻，无法据此判断车辆去向。</small></p>
        <p v-if="day >= traffic.forecastFrom">
          <RouterLink
            :to="{
              name: 'navigation',
              query: { day, target: clock, dataset: metric, start: selected },
            }"
          >
            从区域 {{ selected }} 出发 →
          </RouterLink>
        </p>
      </section>
    </aside>
    <article v-if="graph">
      <h2>{{ graph.nodes.length }} 个区域 · {{ graph.edges.length }} 条连线</h2>
      <small>
        圆内为区域编号。点击查看流量，蓝色越深表示本时段{{
          metric === 'inflow' ? '流入' : '流出'
        }}越多。
      </small>
      <TrafficMap :graph="graph" :metric="metric" v-model="selected" />
    </article>
  </main>
</template>
<style scoped>
main {
  max-width: 850px;
}
@media (min-width: 741px) {
  aside {
    position: sticky;
    top: 16px;
  }
}
</style>
