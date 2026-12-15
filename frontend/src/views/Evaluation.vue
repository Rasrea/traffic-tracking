<script setup>
import { computed, ref, reactive, watch } from 'vue'
import { useRoute } from 'vue-router'
import FlowWeight from '../components/FlowWeight.vue'
import PredictionChart from '../components/PredictionChart.vue'
import ErrorTrend from '../components/ErrorTrend.vue'
import { evaluate } from '../api/evaluation'
import { useRequest } from '../composables/useRequest'
import { useMaps } from '../maps'
import { evaluateRange, exportCsv } from '../evaluation'

const { traffic, times, nodes, start } = useMaps()
const { query } = useRoute()
const initial = typeof query.day === 'string' ? query.day : traffic.defaultDay
const ratio =
  query.dataset === 'inflow'
    ? 1
    : query.dataset === 'outflow'
      ? 0
      : Number(query.inflow_weight ?? 0.5)
const form = reactive({
  start: initial,
  end: initial,
  period: '全天',
  from: '07:00',
  to: '08:30',
  percent: ratio >= 0 && ratio <= 1 ? Math.round(100 * ratio) : 50,
})
const metric = ref('mae')
const metrics = ['mae', 'mse', 'rmse']
const unit = computed(() => (metric.value === 'mse' ? '辆²' : '辆'))
const percent = ref(form.percent)
watch(
  () => form.percent,
  (value, _, onCleanup) => {
    const timer = setTimeout(() => {
      percent.value = value
    }, 200)
    onCleanup(() => clearTimeout(timer))
  },
)
const applied = computed(() => ({ ...form, percent: percent.value }))
const progress = ref('')
const day = ref(initial)
const target = ref(times.includes(query.target) ? query.target : traffic.defaultTarget)
const site = ref(start)
const model = ref('')
const weight = computed(() => applied.value.percent / 100)
watch([() => form.start, () => form.end], ([start, end]) => {
  if (day.value < start || day.value > end) day.value = start
})
const { data: batch, error } = useRequest((signal) => {
  const filters = applied.value
  if (filters.end && filters.start > filters.end)
    return Promise.reject(new Error('结束日期不能早于开始日期。'))
  if (
    !/^2014-\d{2}-\d{2}$/.test(filters.start) ||
    !/^2014-\d{2}-\d{2}$/.test(filters.end) ||
    filters.start < traffic.forecastFrom ||
    filters.end > traffic.lastDay
  )
    return Promise.reject(new Error('请选择有效的评估日期范围。'))
  return evaluateRange(
    filters,
    (d) => evaluate(d, filters.percent / 100, signal),
    (d) => (progress.value = d),
  )
})
const ranking = computed(() =>
  [...(batch.value?.rows || [])].sort((a, b) => a[metric.value] - b[metric.value]),
)
const average = computed(
  () => ranking.value.reduce((sum, r) => sum + r[metric.value], 0) / ranking.value.length,
)
const { data: report, error: detailError } = useRequest(async (signal) => {
  if (!batch.value) return null
  return day.value === applied.value.start
    ? batch.value.first
    : evaluate(day.value, weight.value, signal)
})
const models = computed(() =>
  ranking.value.flatMap((r) => {
    const match = report.value?.results.find((m) => m.id === r.id)
    return match ? [{ ...r, series: match.series }] : []
  }),
)
const current = computed(() => models.value.find((r) => r.id === model.value) || models.value[0])
const index = computed(() => report.value?.times.indexOf(target.value))
const mode = ref('error')
const modes = { error: '绝对误差', actual: '实际流量', pred: '预测流量' }
const cells = computed(() =>
  current.value
    ? Object.entries(report.value.observations).map(([id, values]) => {
        const actual = values[index.value],
          pred = current.value.series[id][index.value],
          delta = pred - actual
        return { id, ...nodes[id], actual, pred, delta, error: Math.abs(delta) }
      })
    : [],
)
const top = computed(() => [...cells.value].sort((a, b) => b.error - a.error).slice(0, 10))
const peak = computed(() => Math.max(0, ...cells.value.map((c) => c[mode.value])))
const palette = ['#bbebd8', '#dbefac', '#ffe29a', '#ffb477', '#f27d63']
function describe(c) {
  return (
    '区域 ' +
    c.id +
    ' · 预测 ' +
    c.pred.toFixed(2) +
    ' · 实际 ' +
    c.actual.toFixed(2) +
    ' · 绝对误差 ' +
    c.error.toFixed(2) +
    ' 辆'
  )
}
const link = (forecast) => ({
  name: 'navigation',
  query: {
    day: day.value,
    target: target.value,
    dataset: 'combined',
    inflow_weight: weight.value,
    forecast,
  },
})
function winners(rows, key) {
  const tied = rows.filter((r) => r[key] === rows[0][key])
  return tied.length > 1 ? tied.length + ' 个算法并列' : tied[0]?.name
}
const periodLabel = computed(() =>
  applied.value.period === '自定义'
    ? applied.value.from + '–' + applied.value.to + ' UTC'
    : applied.value.period,
)
function download() {
  const f = applied.value
  exportCsv(
    [
      ['开始日期 UTC', '结束日期 UTC', '时段', '流入权重', '流出权重', '每算法样本量', '排名指标'],
      [
        f.start,
        f.end,
        periodLabel.value,
        weight.value,
        (100 - f.percent) / 100,
        ranking.value[0].total.count,
        metric.value.toUpperCase(),
      ],
      ...batch.value.notices.map((n) => [n]),
      [],
      ['算法', 'MAE', 'MSE', 'RMSE', '偏差'],
      ...ranking.value.map((r) => [r.name, r.mae, r.mse, r.rmse, r.bias]),
      [],
      ['全天 UTC', '算法', 'MAE', 'MSE', 'RMSE'],
      ...ranking.value.flatMap((r) =>
        r.slots.map((s, i) => [report.value.times[i], r.name, s.mae, s.mse, s.rmse]),
      ),
      [],
      ['明细日期 UTC', '时刻', '算法', '区域', '预测', '实际', '绝对误差'],
      ...models.value.flatMap((r) =>
        cells.value.map((c) => {
          const pred = r.series[c.id][index.value]
          return [day.value, target.value, r.name, c.id, pred, c.actual, Math.abs(pred - c.actual)]
        }),
      ),
      [],
      ['日期 UTC', '时刻', '区域', '实际', ...models.value.map((r) => r.name)],
      ...report.value.times.map((t, i) => [
        day.value,
        t,
        site.value,
        report.value.observations[site.value][i],
        ...models.value.map((r) => r.series[site.value][i]),
      ]),
    ],
    '预测评估_' + f.start + '_' + f.end,
  )
}
</script>
<template>
  <main>
    <article>
      <h2>时空预测评估</h2>
      <div class="controls">
        <label>
          开始日期（UTC）
          <input
            type="date"
            required
            v-model="form.start"
            :min="traffic.forecastFrom"
            :max="traffic.lastDay"
          />
        </label>
        <label>
          结束日期（UTC）
          <input
            type="date"
            required
            v-model="form.end"
            :min="traffic.forecastFrom"
            :max="traffic.lastDay"
          />
        </label>
        <label>
          评估时段
          <select v-model="form.period">
            <option v-for="p in ['全天', '早高峰', '晚高峰', '平峰', '自定义']">{{ p }}</option>
          </select>
        </label>
        <label>
          排名指标
          <select v-model="metric">
            <option v-for="m in metrics" :value="m">{{ m.toUpperCase() }}</option>
          </select>
        </label>
        <template v-if="form.period === '自定义'">
          <label>
            起始时刻（UTC）
            <select v-model="form.from">
              <option v-for="t in times">{{ t }}</option>
            </select>
          </label>
          <label>
            截止时刻（含）
            <select v-model="form.to">
              <option v-for="t in times">{{ t }}</option>
            </select>
          </label>
        </template>
        <FlowWeight class="weight" v-model="form.percent" />
        <button type="button" @click="download" :disabled="form.percent !== percent || !current">
          导出 CSV
        </button>
      </div>
      <small>
        纽约当地时间 07:00 至 09:00 为早高峰，17:00 至 19:00
        为晚高峰，其余为平峰。自定义时段可跨午夜。
      </small>
    </article>
    <p role="alert" v-if="error">{{ error }}</p>
    <article v-else-if="!batch" role="status">正在评估 {{ progress }} …</article>
    <section v-else>
      <p class="caption">
        {{ applied.start }} 至 {{ applied.end }} · {{ batch.days.length }} 天 · {{ periodLabel }} ·
        流入 {{ applied.percent }}% / 流出 {{ 100 - applied.percent }}% · 每个算法
        {{ ranking[0].total.count.toLocaleString() }} 次预测
      </p>
      <div class="stats">
        <article>
          <small>最优算法</small>
          <strong>{{ winners(ranking, metric) }}</strong>
        </article>
        <article>
          <small>最低 {{ metric.toUpperCase() }} · {{ unit }}</small>
          <strong>{{ ranking[0][metric].toFixed(2) }}</strong>
        </article>
        <article>
          <small>各算法平均 {{ metric.toUpperCase() }} · {{ unit }}</small>
          <strong>{{ average.toFixed(2) }}</strong>
        </article>
      </div>
      <small v-for="notice in batch.notices" class="notice">{{ notice }}</small>
      <div class="pair">
        <article>
          <h2>算法误差排名</h2>
          <small>仅比较所有日期均可用的算法，彩条越短误差越小。</small>
          <div class="scroll">
            <table class="scores">
              <thead>
                <tr>
                  <th>算法</th>
                  <th v-for="m in metrics">{{ m.toUpperCase() }}</th>
                  <th>偏差</th>
                  <th>路线</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="r in ranking"
                  :key="r.id"
                  :class="{ winner: r[metric] === ranking[0][metric] }"
                >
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
                  <td v-for="m in [...metrics, 'bias']" :class="{ active: m === metric }">
                    {{ r[m].toFixed(2) }}
                  </td>
                  <td><RouterLink :to="link(r.id)">导航</RouterLink></td>
                </tr>
              </tbody>
            </table>
          </div>
          <small>
            MAE 表示平均差多少辆。MSE（辆²）对大误差更敏感。RMSE 是 MSE
            的平方根。偏差为正表示整体高估，为负表示低估。
          </small>
          <small>
            常规模型参考最近 {{ batch.first.window }} 个时段。ATFM
            还参考前两天同一时段和外部特征，测试期为 12 月 4 日至 31 日。
          </small>
        </article>
        <ErrorTrend :ranking="ranking" :times="batch.first.times" :metric="metric" />
      </div>
      <article>
        <h2>区域流量明细</h2>
        <div class="controls">
          <label>
            明细日期（UTC）
            <select v-model="day">
              <option v-for="d in batch.days">{{ d }}</option>
            </select>
          </label>
          <label>
            目标时刻（UTC）
            <select v-model="target">
              <option v-for="t in batch.first.times">{{ t }}</option>
            </select>
          </label>
          <label>
            区域分析算法
            <select :value="current?.id" @change="model = $event.target.value">
              <option v-for="r in models" :value="r.id">{{ r.name }}</option>
            </select>
          </label>
          <label>
            地图显示
            <select v-model="mode">
              <option v-for="(label, id) in modes" :value="id">{{ label }}</option>
            </select>
          </label>
        </div>
        <small>
          明细可查看当天任一时刻，不受上方排名时段限制。点击方格或区域编号，更新下方的全天流量图。
        </small>
      </article>
      <p v-if="detailError" role="alert">{{ detailError }}</p>
      <p v-else-if="!report" role="status">正在读取区域流量…</p>
      <template v-else-if="current">
        <div class="pair">
          <article>
            <h2>{{ mode === 'error' ? '预测误差' : modes[mode] }}热力图</h2>
            <small>{{ current.name }} · {{ target }} UTC · 格内数字为区域编号</small>
            <div class="heat">
              <button
                v-for="c in cells"
                :key="c.id"
                :style="{
                  gridRow: c.row + 1,
                  gridColumn: c.col + 1,
                  background: palette[Math.round((4 * c[mode]) / (peak || 1))],
                }"
                :title="describe(c)"
                :aria-label="describe(c)"
                :aria-pressed="site === c.id"
                @click="site = c.id"
              >
                {{ c.id }}
              </button>
            </div>
            <div class="scale">
              0
              <span v-for="color in palette" :style="{ background: color }"></span>
              {{ peak.toFixed(2) }} 辆
            </div>
            <small>{{ describe(cells.find((c) => c.id === site)) }}</small>
          </article>
          <article>
            <h2>误差最大区域 TOP 10</h2>
            <small>按绝对误差从大到小排列，单位为辆。</small>
            <div class="scroll">
              <table>
                <thead>
                  <tr>
                    <th>区域</th>
                    <th>预测</th>
                    <th>实际</th>
                    <th>绝对误差</th>
                    <th>方向</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="c in top" :class="{ active: site === c.id }">
                    <td>
                      <button @click="site = c.id">区域 {{ c.id }}</button>
                    </td>
                    <td>{{ c.pred.toFixed(2) }}</td>
                    <td>{{ c.actual.toFixed(2) }}</td>
                    <td>{{ c.error.toFixed(2) }}</td>
                    <td>{{ c.delta > 0 ? '高估' : c.delta < 0 ? '低估' : '一致' }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </article>
        </div>
        <PredictionChart
          v-model="site"
          :key="
            day +
            models
              .map((r) => r.id)
              .sort()
              .join()
          "
          :report="report"
          :ranking="models"
        />
      </template>
    </section>
  </main>
</template>
<style scoped>
.controls,
.stats,
.pair {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  column-gap: 18px;
}
.controls {
  align-items: center;
  row-gap: 12px;
  margin: 14px 0;
}
.controls :deep(label) {
  margin: 0;
}
.controls :deep(input),
.controls select {
  min-width: 0;
}
.controls .weight {
  grid-column: span 2;
}
.controls button {
  font-weight: 650;
}
.stats {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.controls button {
  grid-column: span 2;
  background: var(--gold);
  color: var(--ink);
  border: 2px solid var(--ink) !important;
}
button:disabled {
  opacity: 0.5;
  cursor: default;
}
.stats article {
  padding: 17px;
  background: #f8fbff;
}
.stats article:first-child {
  background: #fff0bd;
}
.stats strong {
  display: block;
  font-size: 20px;
  margin-top: 6px;
  overflow-wrap: anywhere;
}
.pair {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.pair article,
.stats article {
  min-width: 0;
}
.caption,
.notice {
  margin: 0 0 15px;
  font-size: 14px;
}
.notice {
  color: #875110;
}
.winner td:first-child {
  font-weight: 700;
  color: #1749b8;
}
.scores td,
.scores th {
  padding: 12px 5px;
  font-size: 13px;
}
.heat {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 4px;
  margin: 14px auto;
}
.heat button {
  margin: 0;
  border-radius: 5px;
  color: var(--ink);
  padding: 5px;
  font-size: 13px;
  font-weight: 600;
}
.heat button:hover,
.heat button[aria-pressed='true'] {
  box-shadow: inset 0 0 0 2px var(--ink);
}
.scale {
  display: flex;
  gap: 4px;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  margin-bottom: 10px;
}
.scale span {
  width: 10%;
  height: 10px;
}
@media (max-width: 1060px) {
  .pair {
    grid-template-columns: 1fr;
  }
  .controls {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 480px) {
  .controls,
  .stats {
    column-gap: 9px;
  }
  .stats {
    grid-template-columns: 1fr;
  }
  .stats article {
    padding: 10px;
  }
  .stats strong {
    font-size: 16px;
  }
}
</style>
