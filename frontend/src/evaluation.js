const colors = ['#315ad4', '#be4f20', '#8e45bc', '#008279', '#c12a65', '#946200']
const nyClock = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'America/New_York',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})
export function inPeriod(day, time, { period, from, to }) {
  if (period === '全天') return true
  if (period === '自定义')
    return from <= to ? time >= from && time <= to : time >= from || time <= to
  const local = nyClock.format(new Date(day + 'T' + time + ':00Z'))
  const morning = local >= '07:00' && local < '09:00'
  const evening = local >= '17:00' && local < '19:00'
  return period === '早高峰' ? morning : period === '晚高峰' ? evening : !morning && !evening
}

function empty() {
  return { count: 0, abs: 0, square: 0, sum: 0 }
}
function add(total, error) {
  total.count++
  total.abs += Math.abs(error)
  total.square += error * error
  total.sum += error
}
export function scores({ count, abs, square, sum }) {
  const mse = square / count
  return { mae: abs / count, mse, rmse: Math.sqrt(mse), bias: sum / count }
}

// 各时段保留误差的和与样本数。跨天汇总后再开平方，避免直接平均每天的 RMSE。
export function accumulate(rows, report, day, filters) {
  const selected = report.times.map((time) => inPeriod(day, time, filters))
  const ids = Object.keys(report.observations)
  return report.results.flatMap((model, i) => {
    let row = rows?.find((r) => r.id === model.id)
    if (rows && !row) return []
    row ??= {
      id: model.id,
      name: model.name,
      color: colors[i % colors.length],
      total: empty(),
      slots: report.times.map(empty),
    }
    for (const id of ids) {
      report.observations[id].forEach((value, index) => {
        const error = model.series[id][index] - value
        add(row.slots[index], error)
        if (selected[index]) add(row.total, error)
      })
    }
    return [row]
  })
}

export async function evaluateRange(filters, load, progress) {
  let rows, first
  const notices = new Set(),
    days = []
  for (
    let date = new Date(filters.start + 'T00:00Z');
    date.toISOString().slice(0, 10) <= filters.end;
    date.setUTCDate(date.getUTCDate() + 1)
  ) {
    const day = date.toISOString().slice(0, 10)
    progress(day)
    const report = await load(day)
    first ??= report
    days.push(day)
    if (report.notice) notices.add(report.notice)
    rows = accumulate(rows, report, day, filters)
  }
  if (!rows?.[0]?.total.count) throw new Error('所选范围没有可比较的预测，请调整日期或时段。')
  return {
    first,
    days,
    notices: [...notices],
    rows: rows.map((r) => ({ ...r, ...scores(r.total), slots: r.slots.map(scores) })),
  }
}

export function exportCsv(lines, filename) {
  const csv = lines
    .map((row) => row.map((v) => '"' + String(v ?? '').replaceAll('"', '""') + '"').join(','))
    .join('\r\n')
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' }))
  link.download = filename + '.csv'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
