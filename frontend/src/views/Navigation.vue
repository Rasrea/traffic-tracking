<script setup>
import { computed, ref, reactive, watch } from 'vue'
import { useRoute } from 'vue-router'
import { defaultDay, defaultTarget } from '../time'
import { getMap, compareRoutes } from '../api/navigation'
import { useRequest } from '../composables/useRequest'
import RouteMap from '../components/RouteMap.vue'

const { query } = useRoute()
const forecast = ref(query.forecast || 'weighted')
const form = reactive({
  day: query.day || defaultDay,
  dataset: query.dataset || 'inflow',
  target: query.target || defaultTarget,
  start: query.start || '0',
  end: query.end || '74',
  alpha: 50,
  search: 'dijkstra',
})
const { data: map, error: mapError } = useRequest(getMap)
const { data: comparison, error } = useRequest((signal) =>
  compareRoutes({ ...form, alpha: form.alpha / 100 }, signal),
)
const route = computed(() => comparison.value?.find((r) => r.id === forecast.value))
watch(comparison, (rows) => {
  if (rows && !route.value) forecast.value = 'weighted'
})
function swap() {
  const start = form.start
  form.start = form.end
  form.end = start
}
</script>
<template>
  <main>
    <p role="alert" v-if="error || mapError">{{ error || mapError }}</p>
    <div class="grid" v-if="map">
      <aside>
        <h2>纽约区域导航</h2>
        <label>
          日期（UTC）
          <input type="date" min="2014-01-02" max="2014-12-31" v-model="form.day" />
        </label>
        <label>
          目标时段
          <select v-model="form.target">
            <option v-for="t in map.targets">{{ t }}</option>
          </select>
        </label>
        <label>
          交通指标
          <select v-model="form.dataset">
            <option value="inflow">区域流入</option>
            <option value="outflow">区域流出</option>
          </select>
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
          步数权重
          <b>{{ form.alpha }}%</b>
          <input type="range" v-model.number="form.alpha" min="0" max="100" step="5" />
          <small>
            优先低流量
            <span>优先少走几步</span>
          </small>
        </label>
        <label>
          路径算法
          <select v-model="form.search">
            <option v-for="(name, id) in map.options.search" :value="id">{{ name }}</option>
          </select>
        </label>
        <label>
          预测算法
          <select v-model="forecast">
            <option v-for="r in comparison" :key="r.id" :value="r.id">{{ r.name }}</option>
          </select>
        </label>
        <p>
          每次只向上下左右相邻区域移动。每步代价按权重合并一步和两端区域的平均流量（每 100 辆算 1
          单位）。
        </p>
        <small>
          这是基于出租车区域流量的选路实验。网格相邻不能保证道路通行，代价也不代表实际耗时。
        </small>
      </aside>
      <section v-if="route">
        <article>
          <small>
            {{ route.day }} · {{ route.target }} UTC · {{ route.name }} ·
            {{ route.segments.length }} 步
          </small>
          <h2>区域 {{ route.path[0] }} → 区域 {{ route.path.at(-1) }}</h2>
          <strong>预测代价 {{ route.total.toFixed(3) }}</strong>
          　实际代价 {{ route.replay.toFixed(3) }}
          <p v-if="route.notice">{{ route.notice }}</p>
          <RouteMap :network="map" :result="route"></RouteMap>
          <small>蓝色为推荐路线，橙色越深表示预测流量越大。悬停查看数值。</small>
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
                <th>步数</th>
                <th>预测代价</th>
                <th>实际代价</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in comparison" :key="r.id" :class="{ active: r.id === forecast }">
                <td>
                  <button @click="forecast = r.id">{{ r.name }}</button>
                </td>
                <td>{{ r.segments.length }}</td>
                <td>{{ r.total.toFixed(3) }}</td>
                <td>{{ r.replay.toFixed(3) }}</td>
              </tr>
            </tbody>
          </table>
        </article>
        <article>
          <h2>沿途区域</h2>
          <table v-if="route.segments.length">
            <thead>
              <tr>
                <th>区域</th>
                <th>到达区域预测（辆）</th>
                <th>预测代价</th>
                <th>实际代价</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="s in route.segments">
                <td>{{ s.u }} → {{ s.v }}</td>
                <td>{{ route.flows[s.v].toFixed(1) }}</td>
                <td>{{ s.weight }}</td>
                <td>{{ s.observed }}</td>
              </tr>
            </tbody>
          </table>
          <p v-else>你已经在目的地。</p>
        </article>
      </section>
      <p v-else-if="!error" role="status">正在读取纽约流量并比较路线…</p>
    </div>
  </main>
</template>
