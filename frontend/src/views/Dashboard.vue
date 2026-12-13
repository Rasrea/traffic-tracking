<script setup>
import { ref, computed } from 'vue'
import StreetMap from '../components/StreetMap.vue'
import RouteMap from '../components/RouteMap.vue'
import { getSnapshot } from '../api/traffic'
import { evaluate } from '../api/evaluation'
import { defaultRegion, getMap, getRoute } from '../api/navigation'
import { useRequest } from '../composables/useRequest'
import { defaultDay, defaultTarget, times } from '../time'

const day = ref(defaultDay)
const clock = ref(defaultTarget)
function withHistory(load) {
  if (!day.value || day.value === '2014-01-01')
    return Promise.reject(new Error('缺少前一天的历史，请选择 1 月 2 日及以后的日期。'))
  return load()
}
const { data: graph, error } = useRequest((signal) => getSnapshot(day.value, clock.value, signal))
const { data: map, error: mapError } = useRequest(getMap)
const { data: report, error: reportError } = useRequest((signal) =>
  withHistory(() => evaluate(day.value, 'inflow', signal)),
)
const { data: route, error: routeError } = useRequest((signal) =>
  withHistory(() =>
    getRoute({ region: defaultRegion, day: day.value, target: clock.value }, signal),
  ),
)
const ranking = computed(() =>
  report.value ? [...report.value.results].sort((a, b) => a.mae - b.mae) : [],
)
const volume = (n) => n.inflow + n.outflow
const top = computed(() => [...graph.value.nodes].sort((a, b) => volume(b) - volume(a)).slice(0, 8))
const peak = computed(() => Math.max(1, ...top.value.flatMap((n) => [n.inflow, n.outflow])))
const total = (key) => graph.value.nodes.reduce((sum, n) => sum + n[key], 0).toLocaleString('zh-CN')
</script>
<template>
  <main>
    <h1>系统总览</h1>
    <article class="traffic">
      <div class="heading">
        <div>
          <small>纽约出租车 · 历史观测</small>
          <h2>区域流量</h2>
        </div>
        <div class="times">
          <label>
            日期（UTC）
            <input type="date" v-model="day" min="2014-01-01" max="2014-12-31" />
          </label>
          <label>
            时刻
            <select v-model="clock">
              <option v-for="time in times">{{ time }}</option>
            </select>
          </label>
        </div>
      </div>
      <p v-if="error" role="alert">{{ error }}</p>
      <p v-else-if="!graph" role="status">正在读取纽约区域数据…</p>
      <template v-else>
        <div class="stats">
          <div>
            流入总量（辆）
            <strong>{{ total('inflow') }}</strong>
          </div>
          <div>
            流出总量（辆）
            <strong>{{ total('outflow') }}</strong>
          </div>
          <div>
            区域数量
            <strong>{{ graph.nodes.length }}</strong>
          </div>
          <div>
            相邻连线
            <strong>{{ graph.edges.length }}</strong>
          </div>
        </div>
        <div class="heading">
          <h3>流入与流出合计最多的 8 个区域</h3>
          <small class="key">
            每 30 分钟 · 辆　
            <i></i>
            流入　
            <i></i>
            流出
          </small>
        </div>
        <div class="chart">
          <div v-for="node in top" :key="node.id">
            <div class="pair">
              <div
                v-for="key in ['inflow', 'outflow']"
                :style="{ height: (node[key] / peak) * 100 + '%' }"
              >
                <em>{{ node[key] }}</em>
              </div>
            </div>
            区域 {{ node.id }}
          </div>
        </div>
        <RouterLink :to="{ name: 'traffic', query: { time: graph.time } }">
          查看该时段的区域网络 →
        </RouterLink>
      </template>
    </article>
    <div class="panels">
      <article>
        <small>纽约区域流入 · 当日平均绝对误差</small>
        <h2>预测评估</h2>
        <p v-if="reportError" role="alert">{{ reportError }}</p>
        <template v-else-if="ranking.length">
          <div v-for="r in ranking" class="score">
            {{ r.name }}
            <b>{{ r.mae.toFixed(2) }} 辆</b>
            <div
              class="bar"
              :style="{ width: (100 * r.mae) / (ranking.at(-1).mae || 1) + '%' }"
            ></div>
          </div>
          <small>数值越小，预测越接近观测。</small>
        </template>
        <RouterLink
          v-if="day > '2014-01-01'"
          :to="{ name: 'evaluation', query: { day, target: clock } }"
        >
          比较预测算法 →
        </RouterLink>
      </article>
      <article>
        <small>流入流出加权和（各 50%） · {{ clock }} 预测</small>
        <h2>导航实验</h2>
        <p v-if="routeError || mapError" role="alert">{{ routeError || mapError }}</p>
        <template v-else-if="route && map">
          <small v-if="route.notice">{{ route.notice }}</small>
          <template v-if="map.streets">
            {{ map.regions[route.region] }} · {{ route.name }} ·
            {{ (route.meters / 1000).toFixed(2) }} km
            <StreetMap :network="map" :result="route" compact />
          </template>
          <RouteMap v-else :network="map" :result="route" />
        </template>
        <RouterLink
          v-if="day > '2014-01-01'"
          :to="{ name: 'navigation', query: { day, target: clock } }"
        >
          规划路线 →
        </RouterLink>
      </article>
    </div>
  </main>
</template>
<style scoped>
h1 {
  font-size: 26px;
  margin: 0 0 20px;
}
h3 {
  font-size: 16px;
  margin: 0;
}
main a {
  display: block;
  font-size: 14px;
  text-decoration: none;
  font-weight: 600;
  margin-top: 18px;
}
main a:hover {
  text-decoration: underline;
}
.heading,
.times {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.heading {
  justify-content: space-between;
}
.times label,
.traffic h2 {
  margin: 0;
}
.times input,
.times select {
  height: 38px;
  margin-top: 4px;
}
.stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  background: #f1f6fc;
  border-radius: 12px;
  padding: 18px 0;
  margin: 20px 0 24px;
}
.stats div {
  padding-left: 12%;
  font-size: 13px;
  color: #536881;
  border-left: 1px solid #dae4f2;
}
.stats div:first-child {
  border: none;
}
.stats strong {
  display: block;
  color: #132c4a;
  font-size: 28px;
  margin-top: 4px;
  font-variant-numeric: tabular-nums;
}
.key i {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 3px;
  margin-right: 5px;
}
.key i,
.pair div {
  background: #3767db;
}
.key i + i,
.pair div + div {
  background: #13a58d;
}
.chart {
  display: grid;
  grid-template-columns: repeat(8, 1fr);
  font-size: 13px;
  text-align: center;
  color: #536881;
  margin-top: 34px;
}
.pair {
  height: 130px;
  display: flex;
  justify-content: center;
  align-items: end;
  gap: 5px;
  margin-bottom: 10px;
  background: repeating-linear-gradient(to top, #e2ebf6 0 1px, transparent 1px 25%);
}
.pair div {
  width: min(34%, 32px);
  border-radius: 5px 5px 0 0;
  position: relative;
}
.pair em {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  font: 12px/22px system-ui;
  color: #213853;
}
.panels {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
}
.panels article {
  display: flex;
  flex-direction: column;
}
.panels :deep(svg) {
  height: 220px;
  margin-bottom: 0;
}
.panels a {
  margin-top: auto;
  padding-top: 16px;
}
.score {
  font-size: 14px;
  margin: 6px 0 14px;
}
.bar {
  background: #5180e6;
}
@media (max-width: 740px) {
  .panels {
    display: block;
  }
  .stats {
    grid-template-columns: 1fr 1fr;
    row-gap: 16px;
  }
  .stats div:nth-child(3) {
    border: none;
  }
  .chart {
    grid-template-columns: repeat(4, 1fr);
    row-gap: 34px;
    font-size: 12px;
  }
  .pair {
    height: 86px;
  }
  .pair em {
    font-size: 10px;
  }
}
</style>
