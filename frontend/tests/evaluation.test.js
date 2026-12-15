import { test } from 'node:test'
import assert from 'node:assert/strict'
import { evaluateRange, inPeriod } from '../src/evaluation.js'

test('纽约高峰随夏令时变化，自定义 UTC 时段可以跨午夜', () => {
  const morning = { period: '早高峰' }
  assert.equal(inPeriod('2014-12-04', '11:00', morning), false)
  assert.equal(inPeriod('2014-07-01', '11:00', morning), true)
  assert.equal(inPeriod('2014-12-04', '12:00', morning), true)
  assert.equal(inPeriod('2014-12-04', '14:00', morning), false)
  const filter = { period: '自定义', from: '23:30', to: '00:30' }
  for (const t of ['23:30', '00:00', '00:30']) assert.ok(inPeriod('2014-12-04', t, filter))
  assert.equal(inPeriod('2014-12-04', '01:00', filter), false)
})

test('跨日按样本合并误差，仅比较全程可用的模型，曲线保留全天', async () => {
  const filters = { start: '2014-12-04', end: '2014-12-05', period: '早高峰' }
  function load(day) {
    const first = day === filters.start
    const row = { id: 'a', series: { 0: [3, first ? 1 : 8] } }
    return {
      times: ['00:00', '12:00'],
      observations: { 0: [1, 4] },
      results: first ? [row, { ...row, id: 'b' }] : [row],
    }
  }
  const { rows, days } = await evaluateRange(filters, load, () => {})
  assert.deepEqual(days, [filters.start, filters.end])
  assert.equal(rows.length, 1)
  assert.equal(rows[0].total.count, 2)
  assert.equal(rows[0].mae, 3.5)
  assert.equal(rows[0].bias, 0.5)
  assert.equal(rows[0].rmse, Math.sqrt(12.5))
  assert.equal(rows[0].slots[0].mae, 2)
  await assert.rejects(
    evaluateRange({ ...filters, period: '晚高峰' }, load, () => {}),
    /没有可比较/,
  )
})
