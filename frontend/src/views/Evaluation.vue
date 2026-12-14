<script setup>
import FlowWeight from '../components/FlowWeight.vue'
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import PredictionChart from '../components/PredictionChart.vue'
import { evaluate } from '../api/evaluation'
import { useRequest } from '../composables/useRequest'
import { useMaps } from '../maps'
const { traffic } = useMaps()

const colors = ['#315ad4', '#be4f20', '#8e45bc', '#008279', '#c12a65', '#946200']

const { query } = useRoute()
const day = ref(query.day || traffic.defaultDay)
// 旧链接中的单向指标对应滑块两端。
const weight =
  query.dataset === 'inflow'
    ? 1
    : query.dataset === 'outflow'
      ? 0
      : Number(query.inflow_weight ?? 0.5)
const inflowPercent = ref(weight >= 0 && weight <= 1 ? Math.round(weight * 100) : 50)
const inflowWeight = computed(() => inflowPercent.value / 100)
const target = ref(query.target || traffic.defaultTarget)
const metric = ref('mae')
const { data: report, error } = useRequest((signal) =>
  evaluate(day.value, inflowWeight.value, signal),
)
const ranking = computed(() =>
  report.value.results
    .map((r, i) => ({ ...r, color: colors[i % colors.length] }))
    .sort((a, b) => a[metric.value] - b[metric.value]),
)
</script>
<template>
  <main class="grid">
    <aside>
      <h2>时空预测评估</h2>
      <small>{{ traffic.name }} · 流入流出加权和</small>
      <FlowWeight v-model="inflowPercent" />
      <label>
        评估日期（UTC）
        <input type="date" :min="traffic.forecastFrom" :max="traffic.lastDay" v-model="day" />
      </label>
      <label>
        排名依据
        <select v-model="metric">
          <option value="mae">平均绝对误差 · MAE</option>
          <option value="mse">均方误差 · MSE</option>
          <option value="rmse">均方根误差 · RMSE</option>
        </select>
      </label>
      <p>
        MAE 看平均差多少辆。MSE 把误差平方后取平均，对大误差更敏感。RMSE 是 MSE
        的平方根。三项都越小越好。
      </p>
      <p>偏差是预测减去观测的平均值。正数表示整体偏高，负数表示整体偏低。</p>
      <label v-if="report">
        导航目标时段
        <select v-model="target">
          <option v-for="t in report.times">{{ t }}</option>
        </select>
      </label>
      <p>点击“导航”，用当前日期、时段和流量权重的预测结果规划区域路线。</p>
    </aside>
    <section>
      <p role="alert" v-if="error">{{ error }}</p>
      <article v-else-if="!report" role="status">正在读取数据并逐时段评估…</article>
      <template v-else>
        <article>
          <small>
            流入 {{ inflowPercent }}% + 流出 {{ 100 - inflowPercent }}%　/　每 30 分钟 ·
            流量单位为辆
          </small>
          <h2>全网误差排名</h2>
          <strong>{{ report.count }} 次预测 / 算法</strong>
          <p>
            {{ Object.keys(report.observations).length }} 个位置 ×
            {{ report.times.length }} 个时段。常规模型用连续 {{ report.window }} 个时段预测下一段。
          </p>
          <p>ATFM 用最近 4 个时段、前两天同一时段和外部特征。原版测试期为 12 月 4 日至 31 日。</p>
          <p v-if="report.notice" role="status">{{ report.notice }}</p>
          <div class="scroll">
            <table class="scores">
              <thead>
                <tr>
                  <th>算法</th>
                  <th>MAE</th>
                  <th>MSE（辆²）</th>
                  <th>RMSE</th>
                  <th>偏差</th>
                  <th>导航</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="r in ranking" :key="r.id">
                  <td>
                    {{ r.name }}
                    <div
                      class="bar"
                      :style="{
                        background: r.color,
                        width: (100 * r[metric]) / (ranking.at(-1)[metric] || 1) + '%',
                      }"
                    ></div>
                  </td>
                  <td
                    v-for="key in ['mae', 'mse', 'rmse', 'bias']"
                    :class="{ active: key === metric }"
                  >
                    {{ r[key].toFixed(2) }}
                  </td>
                  <td>
                    <RouterLink
                      :to="{
                        name: 'navigation',
                        query: {
                          forecast: r.id,
                          target,
                          dataset: 'combined',
                          inflow_weight: inflowWeight,
                          day,
                        },
                      }"
                    >
                      导航
                    </RouterLink>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <small>
            彩条表示所选误差，越短越好。邻域算法会参考相邻区域。
            <span>ATFM 使用全图信息。</span>
          </small>
        </article>
        <PredictionChart :report="report" :ranking="ranking" />
      </template>
    </section>
  </main>
</template>
