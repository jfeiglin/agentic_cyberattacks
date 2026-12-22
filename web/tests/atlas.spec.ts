import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'
import type { Atlas } from '../src/types'

const data: Atlas = JSON.parse(readFileSync('../build/site/atlas.json', 'utf8'))
const numbers = (n: number) => n.toLocaleString('en-US')

test('the two country layers agree with the downloadable chart tables', async ({ page }) => {
  await page.goto('./')
  await expect(page.locator('.geo-world path').first()).toBeVisible()
  for (const [layer, file] of [
    ['Victims', 'victim-map.csv'],
    ['Origins', 'origin-map.csv'],
  ]) {
    await page.getByRole('button', { name: layer, exact: true }).click()
    const rows = readFileSync('../build/site/' + file, 'utf8')
      .trim()
      .split('\n')
      .slice(1)
    const expected = new Map(rows.map((r) => [r.slice(0, 3), Number(r.split(',').at(-1))]))
    await expect(page.locator('.geo-ranking')).toHaveCount(expected.size)
    const ranks = await page.locator('.geo-ranking').allTextContents()
    for (const [id, n] of expected) expect(ranks).toContain(data.countries[id] + n)
  }
  await page.getByRole('button', { name: 'Zoom in' }).click()
  await expect(page.locator('.geo-world > g')).toHaveAttribute('transform', /scale\(1.6\)/)
  await page.getByRole('button', { name: 'Reset zoom' }).click()
  await expect(page.locator('.geo-world > g')).toHaveAttribute('transform', /scale\(1\)/)
})

test('every arc runs from attacker to defender with a permanent arrow', async ({ page }) => {
  await page.goto('./?layer=flows')
  await expect(page.locator('.geo-arrow')).toHaveCount(16)
  await expect(page.locator('.geo-trace').first()).toBeHidden()
  await page.getByRole('button', { name: 'All flows' }).click()
  await expect(page.locator('.geo-arrow')).toHaveCount(await page.locator('.geo-ranking').count())
  const invalid = await page.locator('.geo-route').evaluateAll((routes) =>
    routes.flatMap((route) => {
      const id = route.getAttribute('data-flow')!
      const [from, to] = id.split('-')
      const path = route.querySelector<SVGPathElement>('.geo-arc')!
      const start = path.getPointAtLength(0)
      const end = path.getPointAtLength(path.getTotalLength())
      const arrow = route.querySelector<SVGPathElement>('.geo-arrow')!.getCTM()!
      const tip = end.matrixTransform(path.getCTM()!)
      const forward = (tip.x - arrow.e) * arrow.a + (tip.y - arrow.f) * arrow.b
      const matches = (point: DOMPoint, code: string, role: string) => {
        const marker = document.querySelector<SVGCircleElement>(`[data-endpoint="${code}"] .geo-${role}`)!
        const center = marker.getCTM()!
        const pos = point.matrixTransform(path.getCTM()!)
        return Math.hypot(pos.x - center.e, pos.y - center.f) < 0.01
      }
      return matches(start, from, 'attacker') && matches(end, to, 'defender') && forward > 0 ? [] : [id]
    }),
  )
  expect(invalid).toEqual([])
  await expect(page.locator('[data-flow="CHN-CHN"] .geo-arrow')).toBeVisible()
})

test('phone flows support pause, zoom and route selection', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('./?layer=flows')
  const route = page.locator('[data-flow="CHN-USA"]')
  const pulse = route.locator('.geo-trace')
  await expect(pulse).toHaveCSS('animation-play-state', 'running')
  await page.getByRole('button', { name: 'Pause flows' }).click()
  await expect(pulse).toHaveCSS('animation-play-state', 'paused')
  const arrow = route.locator('.geo-arrow')
  const box = await arrow.boundingBox()
  await page.getByRole('button', { name: 'Zoom in' }).click()
  await expect(page.locator('.geo-world > g')).toHaveAttribute('transform', /scale\(1.6\)/)
  expect((await arrow.boundingBox())!.width).toBeCloseTo(box!.width, 1)
  await page.getByRole('button', { name: 'Play flows' }).click()
  await expect(pulse).toHaveCSS('animation-play-state', 'running')
  await page.getByText('China → United States', { exact: true }).click()
  await expect(page.locator('[data-endpoint="CHN"] .geo-attacker')).toBeVisible()
  await expect(page.locator('[data-endpoint="CHN"] .geo-defender')).toHaveCount(0)
  await expect(page.locator('[data-endpoint="USA"] .geo-defender')).toBeVisible()
})

test('flow selections persist in Search and stay within country filters', async ({ page }) => {
  await page.goto('./?layer=flows&origin=CHN&country=USA')
  await expect(page.locator('.geo-ranking')).toHaveCount(1)
  await expect(page.locator('.geo-route')).toHaveCount(1)
  await page.locator('.geo-ranking').first().click()
  const n = await page.locator('.geo-counts b').first().innerText()
  await page.locator('.geo-actions').getByText('Search').click()
  await expect(page.locator('.search-modes button').first()).toContainText(n)
  await page.reload()
  await expect(page.locator('.search-modes button').first()).toContainText(n)
  await page.getByRole('button', { name: 'Reset', exact: true }).click()
  await expect(page.locator('.search-modes button').last()).toContainText(numbers(data.records.length))
})

test('exact ID, source, record and CSV', async ({ page }) => {
  await page.goto('./?view=search')
  const input = page.getByRole('searchbox', { name: 'Search records' })
  await input.fill('c100')
  await page.locator('.search-modes button').last().click()
  await expect(page.locator('.search-title')).toHaveCount(1)
  const downloading = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Export CSV' }).click()
  const csv = readFileSync(await (await downloading).path(), 'utf8')
  expect(csv).toContain('"C100"')
  expect(csv).not.toContain('"C1000"')
  await page.locator('.search-title').first().click()
  await expect(page.getByRole('dialog')).toHaveAccessibleName('C100 details')
  await expect(page.locator('.record-source').first()).toHaveAttribute('href', /^https:/)
  await page.keyboard.press('Escape')
  await input.fill('PocketOS')
  await expect(page.locator('.search-table')).toContainText('C1031')
  await page.getByRole('button', { name: 'Show C1031 in network' }).click()
  await expect(page.locator('.network-overview')).toContainText('C1031')
})

test('guided network, keyboard navigation, evidence and URL', async ({ page }) => {
  await page.goto('./?view=network')
  await expect(page.locator('.network-canvas canvas').first()).toBeAttached()
  await expect(page.locator('.network-overview')).toContainText('C268')
  await page.locator('.network-inspect').first().click()
  await expect(page.getByRole('heading', { name: 'Evidence' })).toBeVisible()
  await page.getByRole('switch', { name: 'Reported only' }).click()
  await page.reload()
  await expect(page.getByRole('switch')).toBeChecked()
  await page.getByRole('switch').click()
  const find = page.getByRole('combobox', { name: 'Find a record or entity' })
  await find.fill('Claude Code')
  await find.press('Enter')
  await expect(page.locator('.network-overview')).toContainText('Claude Code')
  await page.getByRole('button', { name: 'Collapse', exact: true }).click()
  await expect(page.locator('.network-overview')).toContainText('1 node · 0 edges')
  await page.getByRole('button', { name: 'Expand', exact: true }).click()
  await page.getByText('Show 25 more').click()
  await expect(page.locator('.network-overview')).toContainText('51 nodes')
})

test('phone filters, tab navigation and resizing', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('./')
  await page.getByRole('button', { name: 'Filters' }).click()
  await page.getByRole('checkbox', { name: 'Australia', exact: true }).check()
  await page.getByText('Apply', { exact: true }).click()
  await expect(page.locator('.geo-ranking')).toHaveCount(1)
  for (const tab of ['Search', 'Network', 'Map']) {
    await page.getByRole('navigation', { name: 'Atlas' }).getByText(tab).click()
    await expect(
      page.locator({ Search: '.search-view', Network: '.network', Map: '.geo-page' }[tab]!),
    ).toBeVisible()
    await expect(page.locator('.filter-chip')).toContainText('Australia')
    expect(await page.locator('#root').evaluate((e) => e.scrollWidth <= e.clientWidth)).toBe(true)
  }
})

test('previous chart bookmarks and assets remain reachable', async ({ page, request }) => {
  await page.goto('./#victim-map')
  await expect(page).toHaveURL(/charts\.html#victim-map$/)
  await expect(page.locator('#victim-map')).toBeVisible()
  for (const ext of ['svg', 'csv', 'png']) expect((await request.get('victim-map.' + ext)).ok()).toBe(true)
})

test('review atlas views at the project URL', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('response', (r) => {
    if (!r.ok() && r.status() !== 304) errors.push(r.url())
  })
  for (const [view, selector] of [
    ['map', '.geo-world path'],
    ['flows', '.geo-arrow'],
    ['search', '.search-title'],
    ['network', '.network-canvas canvas'],
  ]) {
    await page.goto(view === 'flows' ? './?layer=flows' : './?view=' + view)
    await expect(page.locator(selector).first()).toBeAttached()
    await page.evaluate(() => document.fonts.ready)
    await page.waitForLoadState('networkidle')
    await page.screenshot({ path: '../build/preview/' + view + '.png' })
    const timing = await page.evaluate(() => performance.now())
    expect(timing).toBeLessThan(15000)
  }
  expect(errors).toEqual([])
})
