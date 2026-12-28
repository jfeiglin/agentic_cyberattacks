import { test, expect, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import type { Atlas, DashboardData, World } from '../src/types'

const read = (file: string) => readFileSync('../build/site/' + file, 'utf8')
const atlas: Atlas = JSON.parse(read('atlas.json'))
const { findings, sections }: DashboardData = JSON.parse(read('dashboard.json'))
const world: World = JSON.parse(read('world.json'))
const numbers = (n: number) => n.toLocaleString('en-US')
const operations = (page: Page) => page.locator('.search-modes button').first()
const fits = (page: Page) => page.locator('#root').evaluate((e) => e.scrollWidth <= e.clientWidth)

test('the first load is light and shows every section', async ({ page }) => {
  const errors: string[] = []
  const files: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('response', (r) => {
    files.push(r.url().split('/').at(-1)!)
    if (!r.ok() && r.status() !== 304) errors.push(r.url())
  })
  await page.goto('./')
  await expect(page.locator('.dash-world path').first()).toBeVisible()
  for (const s of sections) await expect(page.getByRole('heading', { name: s.question })).toBeVisible()
  await page.waitForLoadState('networkidle')
  expect(files).toContain('dashboard.json')
  expect(files).not.toContain('atlas.json')
  expect(errors).toEqual([])
  await page.screenshot({ path: '../build/preview/dashboard.png' })
})

test('every finding counts the operations its records belong to', async () => {
  const operation = new Map(atlas.records.map((r) => [r.id, r.operation]))
  for (const [id, f] of Object.entries(findings)) {
    const found = f.records.map((r) => operation.get(r))
    expect(found, id).not.toContain(undefined)
    expect(new Set(found).size, id).toBe(f.count)
  }
})

// One mark from each chart, and a number from a sentence.
for (const [name, selector] of [
  ['a sentence', '.dash-hero .dash-count'],
  ['a month', '.dash-column:nth-child(10) .dash-stack'],
  ['the month table', '.dash-months tbody tr:nth-child(3) td .dash-count'],
  ['ways in', '[data-finding="access:valid_accounts"].dash-bar'],
  ['AI steps', '[data-finding="ai:TA0043"].dash-bar'],
  ['damage', '[data-finding="damage:exposed"].dash-bar'],
  ['blocked steps', '[data-finding="blocked:model_refusal"].dash-bar'],
  ['the country list', '[data-finding="victim:KOR"].dash-place'],
  ['sectors', '[data-finding="sector:education"].dash-bar'],
  ['agents', '[data-finding="runner:individual_user"].dash-bar'],
  ['agent damage', '[data-finding="agent-damage:destroyed"].dash-bar'],
  ['unknowns', '[data-finding="unknown:origin"].dash-bar'],
]) {
  test(`${name}: a number opens exactly the records it counts`, async ({ page }) => {
    await page.goto('./')
    const summary = page.getByText('Show as a table')
    if (selector.includes('months tbody')) await summary.click()
    const mark = page.locator(selector).first()
    const id = (await mark.getAttribute('data-finding'))!
    await mark.click()
    await expect(operations(page)).toHaveText('Operations ' + numbers(findings[id].count))
    await expect(page.locator('.search-modes button').last()).toHaveText(
      'Records ' + numbers(findings[id].records.length),
    )
    await expect(page.locator('.filter-chip')).toContainText(findings[id].label)
    await page.reload()
    await expect(operations(page)).toContainText(numbers(findings[id].count))
    await page.locator('.filter-chip').click()
    await expect(page.locator('.search-modes button').last()).toContainText(numbers(atlas.records.length))
  })
}

test('the map switches sides and its countries open their records', async ({ page }) => {
  await page.goto('./')
  const map = page.locator('.dash-world svg')
  // Aim at the label point: an outline that crosses the date line has its center elsewhere.
  const at = async (id: string) => {
    await expect(map).toBeVisible()
    const { x, y } = world.shapes.find((s) => s.id === id)!
    const { width } = (await map.boundingBox())!
    return { position: { x: (x * width) / world.width, y: (y * width) / world.width } }
  }
  await map.hover(await at('USA'))
  await expect(page.locator('.dash-world .dash-tooltip')).toContainText(
    'United States' + numbers(findings['victim:USA'].count),
  )
  await page.getByRole('button', { name: 'Attackers', exact: true }).click()
  await page.getByRole('button', { name: /^Show all \d+ countries$/ }).click()
  await expect(page.locator('.dash-place')).toHaveCount(
    Object.keys(findings).filter((id) => /^origin:[A-Z]{3}$/.test(id)).length,
  )
  await map.click(await at('CHN'))
  await expect(operations(page)).toContainText(numbers(findings['origin:CHN'].count))
  await expect(page.locator('.filter-chip')).toContainText('Attackers from · China')
})

test('returning from the records keeps the place on the dashboard', async ({ page }) => {
  await page.goto('./')
  const mark = page.locator('[data-finding="sector:education"]')
  await mark.scrollIntoViewIfNeeded()
  const top = await page.locator('.dash').evaluate((e) => e.scrollTop)
  expect(top).toBeGreaterThan(500)
  await mark.click()
  await expect(page.locator('.search-view')).toBeVisible()
  await page.goBack()
  await expect.poll(() => page.locator('.dash').evaluate((e) => e.scrollTop)).toBeCloseTo(top, -1)
})

test('the dashboard works by keyboard', async ({ page }) => {
  await page.goto('./')
  const month = page.locator('.dash-column .dash-stack').last()
  await month.focus()
  await expect(page.locator('.dash-columns .dash-tooltip')).toBeVisible()
  await page.locator('.dash-cases button').first().focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('dialog')).toHaveAccessibleName('C1031 details')
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await page.locator('[data-finding="access:phishing"]').focus()
  await page.keyboard.press('Enter')
  await expect(operations(page)).toContainText(numbers(findings['access:phishing'].count))
})

test('phone layout, filters and tabs', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('./')
  await expect(page.locator('.dash-world path').first()).toBeAttached()
  expect(await fits(page)).toBe(true)
  expect(await page.locator('.dash').evaluate((e) => e.scrollWidth <= e.clientWidth)).toBe(true)
  await page.screenshot({ path: '../build/preview/dashboard-phone.png' })
  await page.getByRole('navigation', { name: 'Atlas' }).getByText('Records').click()
  await page.getByRole('button', { name: 'Filters' }).click()
  await page.getByRole('combobox', { name: 'Filter category' }).selectOption('country')
  await page.getByRole('checkbox', { name: 'Australia', exact: true }).check()
  await page.getByText('Apply', { exact: true }).click()
  await expect(page.locator('.filter-chip')).toContainText('Australia')
  expect(await fits(page)).toBe(true)
  await page.screenshot({ path: '../build/preview/records-phone.png' })
})

test('record details distinguish low confidence in AI involvement from unrated cases', async ({ page }) => {
  const rated = atlas.records.find((r) => r.aiInvolvementConfidence === 'low')!
  const unrated = atlas.records.find((r) => !r.aiInvolvementConfidence)!
  for (const record of [rated, unrated]) {
    await page.goto('./?view=records&record=' + record.id)
    const dialog = page.getByRole('dialog', { name: record.id + ' details' })
    await expect(dialog).toBeVisible()
    await expect(dialog.getByText('Low confidence in AI involvement')).toHaveCount(record === rated ? 1 : 0)
  }
})

test('exact ID, source, record and CSV', async ({ page }) => {
  await page.goto('./?view=records')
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
  await page.screenshot({ path: '../build/preview/records.png' })
})

test('links to the former views and charts still lead somewhere useful', async ({ page, request }) => {
  await page.goto('./charts.html#victim-map')
  await expect(page).toHaveURL(/agentic_cyberattacks\/#victim-map$/)
  await expect(page.getByRole('heading', { name: 'Who is hit, and by whom?' })).toBeInViewport()
  for (const ext of ['svg', 'csv', 'png']) expect((await request.get('victim-map.' + ext)).ok()).toBe(true)
  await page.goto('./?layer=flows&place=CHN-USA')
  await expect(page.locator('.filter-chip')).toHaveCount(2)
  await expect(page.locator('.search-title').first()).toBeVisible()
  await page.goto('./?view=network&focus=C268')
  await expect(page.getByRole('dialog')).toHaveAccessibleName('C268 details')
  await page.goto('./?view=search')
  await expect(page.locator('.search-title').first()).toBeVisible()
})
