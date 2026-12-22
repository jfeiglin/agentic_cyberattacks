import { describe, expect, it } from 'vitest'
import { flight } from './flight'

describe('Flow arrows', () => {
  const west = { x: 295, y: 132 }
  const east = { x: 899, y: 136 }

  it.each([
    [west, east],
    [east, west],
    [west, west],
    [west, { x: 295, y: 36 }],
    [west, { x: 299, y: 145 }],
  ])('points toward the defender from %o to %o', (from, to) => {
    const { arrow } = flight(from, to)
    const angle = (arrow.angle * Math.PI) / 180
    const remaining = (to.x - arrow.x) * Math.cos(angle) + (to.y - arrow.y) * Math.sin(angle)
    expect(remaining).toBeGreaterThan(0)
    expect(Math.hypot(to.x - arrow.x, to.y - arrow.y)).toBeGreaterThan(25)
  })

  it('separates opposite paths', () => {
    const a = flight(east, west)
    const b = flight(west, east)
    expect(a.path.split('Q')[1].split(' ')[0]).not.toBe(b.path.split('Q')[1].split(' ')[0])
  })

  it('staggers converging arrows along their original arcs', () => {
    const first = flight(east, west)
    const north = { x: 817, y: 61 }
    const next = flight(north, west, [first.arrow])
    expect(next.path).toBe(flight(north, west).path)
    expect(Math.hypot(first.arrow.x - next.arrow.x, first.arrow.y - next.arrow.y)).toBeGreaterThan(23)
  })
})
