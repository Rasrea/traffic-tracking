<script setup>
import { ref, computed, watchEffect } from 'vue'
import CityScene from '../components/CityScene.vue'
import StreetMap from '../components/StreetMap.vue'
import RouteMap from '../components/RouteMap.vue'
import { getSnapshot } from '../api/traffic'
import { evaluate } from '../api/evaluation'
import { getRoute } from '../api/navigation'
import { useRequest } from '../composables/useRequest'
import { useMaps } from '../maps'
import MapPicker from '../components/MapPicker.vue'
const { region, traffic, loadMap, start, end, times } = useMaps()

const day = ref(traffic.defaultDay)
const clock = ref(traffic.defaultTarget)
function withHistory(load) {
  if (!day.value || day.value < traffic.forecastFrom)
    return Promise.reject(
      new Error(`缺少前一天的历史，请选择 ${traffic.forecastFrom} 或之后的日期。`),
    )
  return load()
}
const { data: graph, error } = useRequest((signal) => getSnapshot(day.value, clock.value, signal))
const { data: map, error: mapError } = useRequest(loadMap)
const { data: report, error: reportError } = useRequest((signal) =>
  withHistory(() => evaluate(day.value, 0.5, signal)),
)
const { data: route, error: routeError } = useRequest((signal) =>
  withHistory(() =>
    getRoute({ region: region.value, start, end, day: day.value, target: clock.value }, signal),
  ),
)
const ranking = computed(() =>
  report.value ? [...report.value.results].sort((a, b) => a.mae - b.mae) : [],
)
const volume = (n) => n.inflow + n.outflow
const top = computed(() => [...graph.value.nodes].sort((a, b) => volume(b) - volume(a)).slice(0, 8))
const peak = computed(() => Math.max(1, ...top.value.flatMap((n) => [n.inflow, n.outflow])))
const total = (key) => graph.value.nodes.reduce((sum, n) => sum + n[key], 0).toLocaleString('zh-CN')
const playing = ref(false)
watchEffect(() => {
  if (error.value) playing.value = false
})
watchEffect((cleanup) => {
  if (!playing.value || !graph.value) return
  const next = times.indexOf(clock.value) + 1
  if (next >= times.length) {
    playing.value = false
    return
  }
  const timer = setTimeout(() => (clock.value = times[next]), 2500)
  cleanup(() => clearTimeout(timer))
})
function togglePlayback() {
  if (!playing.value && clock.value === times.at(-1)) clock.value = times[0]
  playing.value = !playing.value
}
const metrics = computed(() => [
  ['流入总量', graph.value && total('inflow'), '辆', 'M19 5 5 19M5 6v13h13'],
  ['流出总量', graph.value && total('outflow'), '辆', 'M5 19 19 5M6 5h13v13'],
  [
    '区域数量',
    graph.value?.nodes.length,
    '个',
    'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  ],
  [
    '相邻连线',
    graph.value?.edges.length,
    '条',
    'M6 6l12 12M6 18 18 6M2 2h6v6H2zM16 2h6v6h-6zM2 16h6v6H2zM16 16h6v6h-6z',
  ],
])
</script>
<template>
  <main>
    <section class="hero">
      <CityScene />
      <div class="intro">
        <div class="kicker">{{ traffic.name }}　/　历史观测</div>
        <h1>城市交通总览</h1>
        <div class="times">
          <label>
            日期（UTC）
            <input
              type="date"
              v-model="day"
              :min="traffic.firstDay"
              :max="traffic.lastDay"
              @change="playing = false"
            />
          </label>
          <label>
            时刻
            <select v-model="clock" @change="playing = false">
              <option v-for="time in times" :key="time">{{ time }}</option>
            </select>
          </label>
          <button
            :disabled="!!error"
            @click="togglePlayback"
            :aria-label="playing ? '暂停播放' : '按半小时播放'"
          >
            {{ playing ? 'Ⅱ 暂停' : '▶ 播放' }}
          </button>
        </div>
      </div>
    </section>
    <div class="stats">
      <div v-for="[label, value, unit, icon] in metrics" :key="label">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="icon" /></svg>
        <div>
          <small>{{ label }}</small>
          <strong :key="value">{{ value ?? '—' }}</strong>
          {{ unit }}
        </div>
      </div>
    </div>
    <div class="panels">
      <article class="traffic">
        <div class="heading">
          <h2>热门区域流量</h2>
          <small class="key">
            <i></i>
            流入　
            <i></i>
            流出
          </small>
        </div>
        <small>按流入与流出总量排名前 8 · 辆 / 30 分钟</small>
        <p v-if="error" role="alert">{{ error }}</p>
        <p v-else-if="!graph" role="status">正在读取区域数据…</p>
        <template v-else>
          <div class="chart">
            <div
              v-for="(node, index) in top"
              :style="{ '--delay': index * 45 + 'ms' }"
              :key="node.id"
            >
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
      <article>
        <h2>预测评估</h2>
        <small>当日流入流出各 50% · 平均绝对误差（辆）</small>
        <p v-if="reportError" role="alert">{{ reportError }}</p>
        <p v-else-if="!report" role="status">正在评估当日预测…</p>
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
          v-if="day >= traffic.forecastFrom"
          :to="{ name: 'evaluation', query: { day, target: clock } }"
        >
          比较预测算法 →
        </RouterLink>
      </article>
    </div>
    <article class="preview">
      <div class="heading">
        <h2>导航实验</h2>
        <MapPicker />
      </div>
      <small>流入流出加权和（各 50%） · {{ clock }} 预测</small>
      <p v-if="routeError || mapError" role="alert">{{ routeError || mapError }}</p>
      <template v-else-if="route && map">
        <small v-if="route.notice">{{ route.notice }}</small>
        <template v-if="map.streets">
          {{ map.regions[region] }} · {{ route.name }} · {{ (route.meters / 1000).toFixed(2) }} km
          <StreetMap :network="map" :result="route" compact />
        </template>
        <RouteMap v-else :network="map" :result="route" />
      </template>
      <RouterLink
        v-if="day >= traffic.forecastFrom"
        :to="{ name: 'navigation', query: { day, target: clock, region } }"
      >
        规划路线 →
      </RouterLink>
    </article>
  </main>
</template>
<style scoped>
.preview .heading {
  flex-wrap: wrap;
  margin-bottom: 12px;
}
.preview :deep(label) {
  margin: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}
.preview :deep(select) {
  width: auto;
  max-width: 200px;
  margin: 0;
}
.hero,
.stats > div {
  border: 2px solid var(--ink);
  border-radius: 12px;
  box-shadow: 3px 4px var(--ink);
  background: var(--paper);
}
.hero {
  position: relative;
  overflow: hidden;
  background: linear-gradient(100deg, #fff7da 10%, #fff6da 34%, #c0ddff 78%);
}
.intro {
  position: relative;
  padding: 26px 32px 30px;
  width: fit-content;
}
.kicker {
  display: flex;
  align-items: center;
  gap: 10px;
  font: bold 13px monospace;
  letter-spacing: 1.5px;
}
.kicker::before {
  content: '';
  width: 40px;
  height: 10px;
  background: repeating-conic-gradient(var(--ink) 0 25%, transparent 0 50%) 0 0/10px 10px;
}
h1 {
  font-size: 40px;
  letter-spacing: 2px;
  margin: 8px 0 14px;
}
.times,
.heading,
.stats > div {
  display: flex;
  gap: 12px;
  align-items: center;
}
.times {
  align-items: end;
}
.times label {
  color: inherit;
  margin: 0;
  font-weight: 600;
}
.times button,
.times input,
.times select {
  display: block;
  height: 38px;
  margin-top: 5px;
  width: auto;
  border: 1.6px solid var(--ink);
  border-radius: 6px;
  padding: 0 10px;
  font: bold 14px system-ui;
  color: inherit;
  background: var(--paper);
}
.times button {
  background: var(--gold);
  box-shadow: 2px 2px var(--ink);
  padding: 0 15px;
}
.times button:hover {
  transform: translateY(-2px);
}
button:disabled {
  opacity: 0.5;
  cursor: default;
}
.stats,
.panels,
.chart {
  display: grid;
  gap: 20px;
}
.stats {
  grid-template-columns: repeat(4, 1fr);
  margin: 22px 0;
}
.stats > div {
  padding: 18px 8%;
  gap: 18px;
  font-size: 13px;
  transition: transform 0.2s;
}
.stats > div:hover {
  transform: translateY(-4px);
}
.stats svg {
  width: 46px;
  height: 46px;
  background: var(--gold);
  margin: 0;
  stroke: var(--ink);
  stroke-width: 2.3;
  fill: none;
  padding: 9px;
  border: 2px solid;
  border-radius: 10px;
}
.stats > div:nth-child(2) svg {
  background: #91b7ff;
}
.stats > div:nth-child(3) svg {
  background: #8adbbf;
}
.stats > div:nth-child(4) svg {
  background: #c6b3ff;
}
.stats strong {
  display: inline-block;
  font: bold 30px/1.15 monospace;
  color: var(--ink);
  animation: pop 0.4s ease-out;
}
@keyframes pop {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
}
.panels {
  grid-template-columns: minmax(0, 1.9fr) minmax(315px, 1fr);
}
.panels article {
  display: flex;
  flex-direction: column;
  min-width: 0;
  margin-bottom: 22px;
}
main a {
  align-self: flex-start;
  display: block;
  font-size: 14px;
  text-decoration: none;
  font-weight: 650;
  margin-top: auto;
  padding-top: 16px;
  color: var(--ink);
  transition: transform 0.2s;
}
main a:hover {
  background: none;
  transform: translateX(5px);
  text-decoration: underline;
  text-decoration-color: var(--gold);
  text-decoration-thickness: 3px;
}
.heading {
  justify-content: space-between;
}
h2 {
  margin: 0 0 6px;
  font-size: 20px;
}
.key i {
  display: inline-block;
  width: 13px;
  height: 13px;
  border: 1.5px solid var(--ink);
  border-radius: 3px;
  margin-right: 6px;
  vertical-align: -2px;
}
.key i,
.pair div {
  background: var(--gold);
}
.key i + i,
.pair div + div {
  background: var(--blue);
}
.chart {
  grid-template-columns: repeat(8, 1fr);
  gap: 0;
  font-size: 12px;
  text-align: center;
  margin: 40px 0 8px;
  flex: 1;
}
.chart > div {
  display: flex;
  flex-direction: column;
}
.chart > div:hover {
  background: #ffbe321a;
  font-weight: bold;
}
.pair {
  min-height: 190px;
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: end;
  gap: 4px;
  margin-bottom: 10px;
  background: repeating-linear-gradient(to top, #dae0e7 0 1px, transparent 1px 25%);
}
.pair div {
  width: min(37%, 28px);
  border-radius: 4px 4px 0 0;
  position: relative;
  box-shadow: inset 0 0 0 1.5px var(--ink);
  transform-origin: bottom;
  animation: rise 0.55s var(--delay) ease-out both;
}
@keyframes rise {
  from {
    transform: scaleY(0);
  }
}
.pair em {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  font: bold 11px/22px monospace;
}
.score {
  font-size: 14px;
  margin: 14px 0 4px;
}
.score b {
  color: inherit;
  font-family: monospace;
}
.bar {
  background: var(--blue);
  height: 8px;
  border: 1px solid var(--ink);
}
.score:first-of-type .bar {
  background: var(--gold);
}
.score + small {
  margin-top: 10px;
}
.preview :deep(svg) {
  max-height: 350px;
}
@media (max-width: 1000px) {
  .stats > div {
    gap: 10px;
    padding: 15px 10px;
  }
  .stats strong {
    font-size: 24px;
  }
  .panels {
    grid-template-columns: 100%;
    gap: 0;
  }
}
@media (max-width: 850px) {
  .intro {
    padding: 20px 18px 28%;
  }
  .hero {
    background: linear-gradient(#fff7da 40%, #b1d8ff);
  }
  .stats {
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
  }
  h1 {
    font-size: 30px;
  }
}
@media (max-width: 600px) {
  .chart {
    grid-template-columns: repeat(4, 1fr);
    row-gap: 30px;
  }
  .pair {
    min-height: 98px;
  }
  .stats svg {
    width: 34px;
    height: 34px;
    padding: 5px;
  }
  .stats strong {
    font-size: 21px;
  }
  .times {
    gap: 6px;
  }
  .times button,
  .times input,
  .times select {
    padding: 0 5px;
    font-size: 12px;
  }
  .intro {
    padding-inline: 12px;
  }
  h2 {
    font-size: 17px;
  }
  .key {
    font-size: 12px;
  }
}
@media (min-width: 851px) and (max-width: 1100px) {
  .intro {
    padding-inline: 20px;
  }
  .hero :deep(.scene) {
    width: calc(100% - 360px);
  }
}
@media (max-width: 360px) {
  .stats > div {
    padding: 12px 6px;
    gap: 5px;
  }
  .stats strong {
    font-size: 18px;
  }
}
</style>
