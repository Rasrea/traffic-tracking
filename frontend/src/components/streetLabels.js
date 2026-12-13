// 沿道路折线走到一半，避免在弯道上把序号标到街道之外。
function midpoint(points) {
  const lengths = points.slice(1).map(([x, y], i) => Math.hypot(x - points[i][0], y - points[i][1]))
  let left = lengths.reduce((sum, n) => sum + n, 0) / 2
  for (const [i, length] of lengths.entries()) {
    if (length && left <= length) {
      return points[i].map((v, k) => v + ((points[i + 1][k] - v) * left) / length)
    }
    left -= length
  }
  return points[0]
}

export function streetLabels(street, route) {
  const occupied = [street.points[route.path[0]], street.points[route.path.at(-1)]]
  return route.segments.map((segment) => {
    const points = route.path
      .slice(segment.path_start, segment.path_end + 1)
      .map((id) => street.points[id])
    const [x, y] = midpoint(points)
    // 短街道和转弯处容易挤在一起，移开编号并用引线指回原位置。
    let badge = [x, y]
    for (let radius = 0; radius < street.width; radius += 115) {
      const count = radius ? 12 : 1
      const candidates = Array.from({ length: count }, (_, i) => {
        const angle = (2 * Math.PI * i) / count
        return [x + radius * Math.cos(angle), y + radius * Math.sin(angle)]
      })
      const free = candidates.find(
        ([a, b]) =>
          a >= 0 &&
          b >= 0 &&
          a <= street.width &&
          b <= street.height &&
          occupied.every(([p, q]) => Math.hypot(a - p, b - q) > 112),
      )
      if (free) {
        badge = free
        break
      }
    }
    occupied.push(badge)
    return { x, y, badge, points: points.join(' '), segment }
  })
}
