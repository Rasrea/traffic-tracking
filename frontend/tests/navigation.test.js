import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { JSDOM } from 'jsdom'
import { setImmediate, setTimeout } from 'node:timers/promises'

test('旧链接打开评估，携带参数进入导航，再切换总览和区域地图', async (t) => {
  const html = readFileSync('dist/index.html', 'utf8')
  const { window } = new JSDOM(html, {
    url: 'http://localhost/evaluation.html?day=2014-12-07&target=12:30',
  })
  t.after(() => window.close())
  for (const key of [
    'window',
    'document',
    'history',
    'location',
    'SVGElement',
    'Element',
    'Node',
    'MutationObserver',
    'HTMLElement',
  ]) {
    globalThis[key] = window[key]
  }
  const requests = []
  const row = {
    id: 'atfm',
    name: 'ATFM',
    mae: 1,
    mse: 1,
    rmse: 1,
    bias: 0,
    series: { 0: [1, 2], 1: [3, 6] },
  }
  const route = {
    ...row,
    path: [0, 2, 1],
    start: '0',
    end: '1',
    meters: 320,
    region: 'midtown',
    segments: [
      { name: 'Test Avenue', path_start: 0, path_end: 1, meters: 140, weight: 0.3, observed: 0.7 },
      { name: '7th Avenue', path_start: 1, path_end: 2, meters: 180, weight: 0.7, observed: 1.3 },
    ],
    flows: { 0: 1, 1: 2 },
    total: 1,
    replay: 2,
  }
  const fixtures = {
    evaluate: {
      results: [row],
      times: ['08:30', '12:30'],
      observations: { 0: [2, 3], 1: [2, 3] },
      window: 6,
      count: 4,
    },
    compare: [route],
    route,
    map: {
      defaultRegion: 'midtown',
      traffic: {
        name: '测试流量',
        firstDay: '2014-01-01',
        forecastFrom: '2014-01-02',
        lastDay: '2014-12-31',
        defaultDay: '2014-12-04',
        defaultTarget: '08:30',
      },
      regions: { midtown: '曼哈顿中城', brooklyn: '布鲁克林', queens: '皇后区', demo: '示例城市' },
      streets: {
        date: '2026-12-05',
        region: 'midtown',
        points: [
          [0, 0],
          [200, 100],
          [90, 50],
        ],
        links: [[0, 1]],
        width: 1000,
        height: 1500,
        anchors: { 0: 0, 1: 1 },
      },
      nodes: { 0: { row: 0, col: 0 }, 1: { row: 0, col: 1 } },
      edges: [['0', '1']],
      options: { search: { astar: 'A*', dijkstra: 'Dijkstra' } },
      targets: ['00:00', '08:30', '12:30', '23:30'],
    },
    traffic: {
      time: '2014-12-04T08:30:00Z',
      nodes: [{ id: 0, row_id: 0, column_id: 0, inflow: 3, outflow: 4 }],
      edges: [],
    },
  }
  globalThis.fetch = async (url) => {
    const request = new URL(url, location.origin)
    requests.push(request)
    if (request.pathname === '/api/map') {
      const region = request.searchParams.get('region')
      return Response.json({
        ...fixtures.map,
        streets: region === 'grid' ? null : { ...fixtures.map.streets, region },
      })
    }
    return Response.json(fixtures[request.pathname.split('/').pop()])
  }
  await import('../dist' + document.querySelector('script').getAttribute('src'))
  await setImmediate()
  const find = (selector) => document.querySelector(selector)
  assert.equal(find('.scores a').textContent.trim(), '导航')
  assert.equal(find('.heat button').getAttribute('aria-pressed'), 'true')
  assert.doesNotMatch(find('main').textContent, /开始评估|预测精度与导航效果对比|最优导航/)
  assert.equal(find('button[type=button]').disabled, false)
  find('.pair td button').click()
  await setImmediate()
  assert.equal(find('.heat button[aria-pressed=true]').textContent.trim(), '1')
  assert.equal(find('section>article:has(.series) select').value, '1')
  const lastDay = document.querySelectorAll('input[type=date]')[1]
  lastDay.value = '2014-12-08'
  lastDay.dispatchEvent(new window.Event('input'))
  await setImmediate()
  assert.match(find('.caption').textContent, /8 次预测/)
  const field = find('[aria-label="流入权重"]')
  assert.equal(field.value, '50')
  assert.equal(find('option[value="outflow"]'), null)
  field.value = '65'
  field.dispatchEvent(new window.Event('input'))
  await setImmediate()
  assert.equal(find('button[type=button]').disabled, true)
  await setTimeout(260)
  assert.equal(find('button[type=button]').disabled, false)
  assert.equal(
    requests.some((r) => r.pathname === '/api/compare'),
    false,
  )
  const evaluation = requests.filter((r) => r.pathname === '/api/evaluate').at(-1).searchParams
  assert.equal(evaluation.get('dataset'), 'combined')
  assert.equal(evaluation.get('inflow_weight'), '0.65')
  assert.match(find('section').textContent, /流出 35%/)
  assert.match(find('.caption').textContent, /8 次预测/)
  assert.equal(evaluation.get('day'), '2014-12-08')
  find('.scores a').click()
  await setImmediate()
  const params = requests.filter((r) => r.pathname === '/api/compare').at(-1).searchParams
  assert.equal(params.get('search'), 'astar')
  assert.equal(params.get('target'), '12:30')
  assert.equal(params.get('day'), '2014-12-07')
  assert.equal(params.get('dataset'), 'combined')
  assert.equal(params.get('inflow_weight'), '0.65')
  assert.match(find('section').textContent, /实际代价/)
  assert.match(find('section').textContent, /ATFM/)
  assert.equal(params.get('region'), 'midtown')
  assert.match(find('section').textContent, /Test Avenue/)
  assert.match(find('section').textContent, /0.32 km/)
  document.querySelectorAll('.street-name')[1].click()
  await setImmediate()
  assert.match(find('.street-info').textContent, /7th Avenue/)
  assert.equal(find('polyline[stroke="#7922c2"]').getAttribute('points'), '90,50 200,100')
  find('.street-target[role="button"]').dispatchEvent(
    new window.MouseEvent('click', { bubbles: true }),
  )
  await setImmediate()
  assert.equal(find('.chosen .street-name').textContent.trim().includes('Test Avenue'), true)
  find('.street-info button').click()
  await setImmediate()
  assert.equal(find('.chosen'), null)
  const indicator = find('[aria-label="交通指标"]')
  indicator.value = 'combined'
  indicator.dispatchEvent(new window.Event('change'))
  await setImmediate()
  const slider = find('[aria-label="流入权重"]')
  assert.equal(slider.value, '65')
  slider.value = '70'
  slider.dispatchEvent(new window.Event('input'))
  await setImmediate()
  const mixed = requests.at(-1).searchParams
  assert.equal(mixed.get('dataset'), 'combined')
  assert.equal(mixed.get('inflow_weight'), '0.7')
  assert.equal(mixed.get('alpha'), '0.5')
  assert.match(find('aside').textContent, /流出 30%/)
  for (const [region, label] of [
    ['brooklyn', '布鲁克林'],
    ['queens', '皇后区'],
  ]) {
    const select = find('[aria-label="地理分布"]')
    select.value = region
    select.dispatchEvent(new window.Event('change'))
    await setImmediate()
    assert.equal(
      requests
        .filter((r) => r.pathname === '/api/compare')
        .at(-1)
        .searchParams.get('region'),
      region,
    )
    assert.equal(find('.street svg').getAttribute('aria-label'), label + ' 道路路线')
    assert.equal(find('input[type=date]').value, '2014-12-07')
  }
  find('nav a[href="/"]').click()
  await setImmediate()
  assert.ok(find('.stats'))
  const picker = find('.preview select')
  assert.equal(picker.value, 'queens')
  assert.match(picker.textContent, /示例城市/)
  picker.value = 'demo'
  picker.dispatchEvent(new window.Event('change'))
  await setImmediate()
  assert.equal(find('.preview svg').getAttribute('aria-label'), '示例城市 道路路线')
  assert.equal(
    requests
      .filter((r) => r.pathname === '/api/route')
      .at(-1)
      .searchParams.get('region'),
    'demo',
  )
  assert.match(find('.kicker').textContent, /测试流量/)
  const motion = find('[role=switch]')
  motion.click()
  await setImmediate()
  assert.equal(document.documentElement.classList.contains('still'), true)
  motion.click()
  const clock = find('.times select')
  clock.value = '23:30'
  clock.dispatchEvent(new window.Event('change'))
  find('.times button').click()
  await setImmediate()
  assert.equal(clock.value, '00:00')
  assert.match(find('.times button').textContent, /暂停/)
  find('.times button').click()
  await setImmediate()
  assert.match(find('.times button').textContent, /播放/)
  find('.traffic a').click()
  await setImmediate()
  assert.ok(find('svg [role=button]'))
  assert.equal(document.title, '区域网络 · 行迹')
  fixtures.compare = [{ ...route, id: 'weighted', name: '加权移动平均' }, route]
  find('nav a[href="/navigation"]').click()
  await setImmediate()
  assert.equal(find('[aria-label="地理分布"]').value, 'demo')
  assert.equal(find('[aria-label="交通指标"]').value, 'combined')
  assert.equal(find('[aria-label="流入权重"]').value, '50')
  assert.equal(find('[aria-label="最短路径算法"]').value, 'astar')
  assert.equal(find('[aria-label="流量预测算法"]').value, 'atfm')
  const date = find('input[type=date]')
  fixtures.compare.pop()
  date.value = '2014-01-02'
  date.dispatchEvent(new window.Event('input'))
  await setImmediate()
  assert.equal(find('[aria-label="流量预测算法"]').value, 'weighted')
  fixtures.compare.push(route)
  date.value = '2014-12-04'
  date.dispatchEvent(new window.Event('input'))
  await setImmediate()
  assert.equal(find('[aria-label="流量预测算法"]').value, 'atfm')
})
