import { inject, ref, provide } from 'vue'
import { useRequest } from './composables/useRequest'
import { getMap } from './api/navigation'

const key = Symbol('maps')

// 首次只读取网格和地图目录，进入需要道路的页面后再加载对应的道路数据。
export function provideMaps() {
  const region = ref('')
  const { data: catalog, error } = useRequest(async (signal) => {
    const grid = await getMap(signal, 'grid')
    if (!signal.aborted) region.value = grid.defaultRegion
    return grid
  })
  provide(key, { region, catalog })
  return { catalog, error }
}

export function useMaps() {
  const { region, catalog } = inject(key)
  const { nodes, regions, traffic, targets: times } = catalog.value
  const ids = Object.keys(nodes)
  return {
    region,
    nodes,
    regions,
    traffic,
    times,
    start: ids[0],
    end: ids.at(-1),
    loadMap: (signal) =>
      region.value === 'grid' ? Promise.resolve(catalog.value) : getMap(signal, region.value),
  }
}

export function gridSize(nodes) {
  const cells = Object.values(nodes)
  return {
    rows: 1 + Math.max(0, ...cells.map((n) => n.row ?? n.row_id)),
    columns: 1 + Math.max(0, ...cells.map((n) => n.col ?? n.column_id)),
  }
}
