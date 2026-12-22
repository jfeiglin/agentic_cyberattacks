import { memo, useMemo, type SVGProps } from 'react'
import type { Ranking } from './data'
import type { Shape } from './types'
import { flight } from './flight'

export const topFlows = 16

function layout(routes: Ranking[], shapes: Map<string, Shape>) {
  const attackers = new Set<string>()
  const defenders = new Set<string>()
  const points = new Map<string, Shape>()
  const legs = routes.flatMap((route, index) => {
    const [from, to] = route.id.split('-').map((id) => shapes.get(id))
    if (!from || !to) return []
    attackers.add(from.id)
    defenders.add(to.id)
    points.set(from.id, from)
    points.set(to.id, to)
    return [{ route, from, to, index }]
  })
  const occupied: { x: number; y: number }[] = [...points.values()]
  const flights = legs
    .map(({ route, from, to, index }) => {
      const { path, arrow } = flight(from, to, occupied)
      occupied.push(arrow)
      const period = 2.4 + Math.hypot(to.x - from.x, to.y - from.y) / 210
      return { ...route, index, path, arrow, period, delay: -((from.x + to.y) % period) }
    })
    .reverse()
  return { flights, points, attackers, defenders }
}

type Props = {
  routes: Ranking[]
  shapes: Map<string, Shape>
  focus: string
  bindings: (id: string) => SVGProps<SVGGElement>
}

export const FlowRoutes = memo(function FlowRoutes({ routes, shapes, focus, bindings }: Props) {
  const { flights, points, attackers, defenders } = useMemo(() => layout(routes, shapes), [routes, shapes])
  const dense = routes.length > topFlows
  const [attacker, defender] = focus.split('-')
  // Paint the focused flight last so it stays visible through crossings.
  const ordered = focus ? flights.slice().sort((a, b) => Number(a.id === focus) - Number(b.id === focus)) : flights
  return (
    <>
      {ordered.map(({ id, count, index, path, arrow, period, delay }) => {
        const active = id === focus
        const dim = !!focus && !active
        const width = (active ? 1.9 : dense ? 0.55 : 1) + Math.sqrt(count) * 0.45
        return (
          <g
            key={id}
            className="geo-route"
            data-flow={id}
            fill="none"
            opacity={dim ? 0.12 : dense && !active ? 0.48 : 1}
            strokeWidth={`calc(${width}px * var(--line-weight, 1))`}
            {...bindings(id)}
          >
            <path className="geo-hit" d={path} stroke="transparent" strokeWidth={12} />
            <path className="geo-arc" d={path} />
            {(active || (!focus && index < topFlows)) && (
              <path
                className="geo-trace"
                d={path}
                pathLength={100}
                style={{ animationDuration: period + 's', animationDelay: delay + 's' }}
              />
            )}
            <g transform={`translate(${arrow.x} ${arrow.y}) rotate(${arrow.angle})`}>
              <path className="geo-arrow" d="M8 0 -7 -6 -4 0 -7 6Z" />
            </g>
          </g>
        )
      })}
      {[...points.values()].map(({ id, x, y }) => {
        const active = id === attacker || id === defender
        return (
          <g
            key={id}
            className="geo-endpoint"
            data-endpoint={id}
            opacity={!focus || active ? 1 : 0.18}
            transform={`translate(${x} ${y})`}
          >
            {(active ? id === defender : defenders.has(id)) && <circle className="geo-defender" r="7" />}
            {(active ? id === attacker : attackers.has(id)) && <circle className="geo-attacker" r="5" />}
          </g>
        )
      })}
    </>
  )
})
