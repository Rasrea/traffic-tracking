<script setup>
import { computed, ref, reactive, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useMaps } from '../maps'
import MapPicker from '../components/MapPicker.vue'
const { region, regions, traffic, loadMap, start, end } = useMaps()
import { compareRoutes } from '../api/navigation'
import { useRequest } from '../composables/useRequest'
import StreetMap from '../components/StreetMap.vue'
import RouteMap from '../components/RouteMap.vue'

const { query } = useRoute()
if (query.region === 'grid' || Object.hasOwn(regions, query.region)) region.value = query.region
const preferredForecast = ref(query.forecast || 'atfm')
const initialWeight = Number(query.inflow_weight ?? 0.5)
const inflowPercent = ref(
  initialWeight >= 0 && initialWeight <= 1 ? Math.round(initialWeight * 100) : 50,
)
const form = reactive({
  region,
  day: query.day || traffic.defaultDay,
  dataset: query.dataset || 'combined',
  target: query.target || traffic.defaultTarget,
  start: query.start || start,
  end: query.end || end,
  alpha: 50,
  search: query.search || 'astar',
})
const { data: map, error: mapError } = useRequest(loadMap)
const { data: comparison, error } = useRequest((signal) =>
  compareRoutes(
    {
      ...form,
      alpha: form.alpha / 100,
      ...(form.dataset === 'combined' ? { inflow_weight: inflowPercent.value / 100 } : {}),
    },
    signal,
  ),
)
// 缺少历史或模型时临时使用加权平均，ATFM 恢复后保留原来的选择。
const forecast = computed({
  get: () =>
    comparison.value?.some((r) => r.id === preferredForecast.value)
      ? preferredForecast.value
      : 'weighted',
  set: (value) => {
    preferredForecast.value = value
  },
})
const route = computed(() => comparison.value?.find((r) => r.id === forecast.value))
const selected = ref(null)
const mapPanel = ref(null)
watch(route, () => {
  selected.value = null
})
function locate(index) {
  if (!map.value.streets) return
  selected.value = index
  mapPanel.value?.scrollIntoView?.({ block: 'center', behavior: 'smooth' })
}
function swap() {
  const start = form.start
  form.start = form.end
  form.end = start
}
</script>
<template>
  <main>
    <p role="status" v-if="!map && !mapError">正在载入区域路网…</p>
    <p role="alert" v-if="error || mapError">{{ error || mapError }}</p>
    <MapPicker v-if="mapError" />
    <div class="grid" v-if="map">
      <aside>
        <h2>路线实验</h2>
        <MapPicker />
        <label>
          日期（UTC）
          <input
            type="date"
            :min="traffic.forecastFrom"
            :max="traffic.lastDay"
            v-model="form.day"
          />
        </label>
        <label>
          目标时段
          <select v-model="form.target">
            <option v-for="t in map.targets">{{ t }}</option>
          </select>
        </label>
        <label>
          交通指标
          <select v-model="form.dataset" aria-label="交通指标">
            <option value="inflow">区域流入</option>
            <option value="outflow">区域流出</option>
            <option value="combined">流入流出加权和</option>
          </select>
        </label>
        <label v-if="form.dataset === 'combined'">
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
          <small>
            加权流量 = 流入量 × {{ inflowPercent }}% + 流出量 × {{ 100 - inflowPercent }}%
          </small>
        </label>
        <label v-for="(label, key) in { start: '起点', end: '终点' }">
          {{ label }}
          <select v-model="form[key]">
            <option v-for="(node, id) in map.nodes" :value="id">
              {{ node.name }}（{{ node.row + 1 }} 行 {{ node.col + 1 }} 列）
            </option>
          </select>
        </label>
        <button @click="swap">⇅　交换起终点</button>
        <label>
          {{ map.streets ? '距离' : '步数' }}权重
          <b>{{ form.alpha }}%</b>
          <input type="range" v-model.number="form.alpha" min="0" max="100" step="5" />
          <small>
            优先低流量
            <span>{{ map.streets ? '优先短距离' : '优先少走几步' }}</span>
          </small>
        </label>
        <label>
          最短路径算法
          <select v-model="form.search" aria-label="最短路径算法">
            <option v-for="(name, id) in map.options.search" :value="id">{{ name }}</option>
          </select>
        </label>
        <label>
          流量预测算法
          <select v-model="forecast" aria-label="流量预测算法">
            <option v-for="r in comparison" :key="r.id" :value="r.id">{{ r.name }}</option>
          </select>
        </label>
        <p v-if="map.streets">
          道路流量由{{
            traffic.name
          }}区域数据模拟映射。起终点取对应网格中心附近的可达道路点。沿实际街道几何计算距离，按穿过各格的长度分摊流量影响。
        </p>
        <p v-else>每步向上下左右的相邻区域移动，按步数和两端平均流量选路。</p>
        <small>仅供实验。实际代价用区域观测值计算，不代表街道实测车流或真实行程时间。</small>
      </aside>
      <section v-if="route">
        <article>
          <small>
            {{ route.day }} · {{ route.target }} UTC · {{ route.name }} ·
            <template v-if="map.streets">
              {{ map.regions[form.region] }} · {{ (route.meters / 1000).toFixed(2) }} km
            </template>
            <template v-else>{{ route.segments.length }} 步</template>
          </small>
          <h2>区域 {{ form.start }} → 区域 {{ form.end }}</h2>
          <strong>预测代价 {{ route.total.toFixed(3) }}</strong>
          　实际代价 {{ route.replay.toFixed(3) }}
          <p
            v-if="map.streets?.outside?.some((id) => id === form.start || id === form.end)"
            role="status"
          >
            所选端点所在网格缺少可达道路点，已取附近网格的道路点。里程从图上的标记位置计算。
          </p>
          <p v-if="route.notice">{{ route.notice }}</p>
          <div v-if="map.streets" ref="mapPanel">
            <StreetMap v-model:selected="selected" :network="map" :result="route" />
          </div>
          <RouteMap v-else :network="map" :result="route"></RouteMap>
          <small>蓝色为推荐路线，橙色越深表示预测流量越大。悬停查看数值。</small>
        </article>
        <article>
          <h2>沿途{{ map.streets ? '道路' : '区域' }}</h2>
          <small v-if="map.streets && route.segments.length">
            点击任意一行定位街道。序号与地图上的圆形标记一致。
          </small>
          <table v-if="route.segments.length">
            <thead>
              <tr>
                <th>{{ map.streets ? '街道' : '区域' }}</th>
                <th>{{ map.streets ? '距离 (m)' : '到达区域预测（辆）' }}</th>
                <th>预测代价</th>
                <th>实际代价</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="(s, i) in route.segments"
                :key="i"
                :class="{ locatable: map.streets, chosen: selected === i }"
                @click="locate(i)"
              >
                <td v-if="map.streets">
                  <button class="street-name" :aria-pressed="selected === i">
                    <span>{{ i + 1 }}</span>
                    {{ s.name }}
                  </button>
                </td>
                <td v-else>{{ s.u }} → {{ s.v }}</td>
                <td>{{ map.streets ? s.meters.toFixed(1) : route.flows[s.v].toFixed(1) }}</td>
                <td>{{ s.weight.toFixed(3) }}</td>
                <td>{{ s.observed.toFixed(3) }}</td>
              </tr>
            </tbody>
          </table>
          <p v-else>你已经在目的地。</p>
        </article>
        <article>
          <h2>同一时段的路线对比</h2>
          <small>
            各模型先按预测选路，再用该时段真实流量给路线评分。实际代价越低越好。点击算法查看路线。
          </small>
          <table>
            <thead>
              <tr>
                <th>预测算法</th>
                <th>{{ map.streets ? '里程 (km)' : '步数' }}</th>
                <th>预测代价</th>
                <th>实际代价</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in comparison" :key="r.id" :class="{ active: r.id === forecast }">
                <td>
                  <button @click="forecast = r.id">{{ r.name }}</button>
                </td>
                <td>{{ map.streets ? (r.meters / 1000).toFixed(2) : r.segments.length }}</td>
                <td>{{ r.total.toFixed(3) }}</td>
                <td>{{ r.replay.toFixed(3) }}</td>
              </tr>
            </tbody>
          </table>
        </article>
      </section>
      <p v-else-if="!error" role="status">正在读取流量并比较路线…</p>
    </div>
  </main>
</template>

<style scoped>
.locatable {
  cursor: pointer;
}
.locatable:hover {
  background: #eef4ff;
}
.chosen,
.chosen:hover {
  background: #f4edff;
  color: #6322b5;
}
.street-name {
  display: flex;
  align-items: center;
  gap: 8px;
  background: none;
  color: #1749b8;
  text-align: left;
}
.street-name span {
  display: grid;
  place-items: center;
  flex: none;
  border-radius: 50%;
  width: 24px;
  height: 24px;
  color: white;
  background: #18449a;
  font-weight: 600;
}
.chosen .street-name {
  color: #6322b5;
  font-weight: 700;
}
.chosen .street-name span {
  background: #7922c2;
}
</style>
