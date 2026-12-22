type Point = { x: number; y: number }

const mix = (a: Point, b: Point, t: number) => ({
  x: a.x + (b.x - a.x) * t,
  y: a.y + (b.y - a.y) * t,
})

// The last two points of de Casteljau's construction give both position and heading.
function arrowOn(points: Point[], t: number) {
  while (points.length > 2) {
    points = points.slice(1).map((point, i) => mix(points[i], point, t))
  }
  const [a, b] = points
  return { ...mix(a, b, t), angle: (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI }
}

function trajectory(a: Point, b: Point) {
  const dx = b.x - a.x
  const dy = b.y - a.y
  const distance = Math.hypot(dx, dy)
  const east = dx > 0
  // Loops and short hops need a wide turn to leave space for the arrow.
  if (distance < 45) {
    const bow = dx < 0 ? -54 : 54
    const y = Math.min(a.y, b.y) - (east ? 75 : 88)
    return [a, { x: a.x - bow, y }, { x: b.x + bow, y }, b]
  }

  // Cap the apex in the northern margin and stagger east/west return paths.
  const top = -48
  const minY = top - Math.sqrt((a.y - top) * (b.y - top))
  const rise = Math.min(74 + Math.abs(dx) * 0.38, Math.min(a.y, b.y) - minY)
  const control = {
    x: (a.x + b.x) / 2 + (east ? 1 : -1) * (dy / distance) * (26 + Math.abs(dy) * 0.63),
    y: Math.min(a.y, b.y) - rise * (east ? 0.72 : 1),
  }
  return [a, control, b]
}

export function flight(a: Point, b: Point, occupied: Point[] = []) {
  const points = trajectory(a, b)
  const [start, ...rest] = points.map((p) => p.x + ',' + p.y)
  const path = 'M' + start + (rest.length === 3 ? 'C' : 'Q') + rest.join(' ')
  const last = points[points.length - 2]
  const speed = rest.length * Math.hypot(b.x - last.x, b.y - last.y)
  const t = 1 - Math.max(34 / speed, 0.055 + 14 / speed)
  let arrow = arrowOn(points, t)
  // When arrivals overlap, slide the lower ranked arrow back along its path.
  for (let u = t - 0.02; u >= 0.69; u -= 0.02) {
    if (occupied.every((p) => Math.hypot(p.x - arrow.x, p.y - arrow.y) >= 24)) break
    arrow = arrowOn(points, u)
  }
  return { path, arrow }
}
