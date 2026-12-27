import { createRequire } from 'node:module'
import { spawn } from 'node:child_process'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { preview } from 'vite'
import assert from 'node:assert/strict'
const { chromium } = createRequire(import.meta.url)(
  process.env.PLAYWRIGHT_PATH || 'playwright',
)
const port = 18765
const child = spawn(
  '.venv/Scripts/python.exe',
  [
    '-B',
    '-m',
    'uvicorn',
    'backend.main:local',
    '--factory',
    '--port',
    String(port),
  ],
  {
    cwd: '..',
    windowsHide: true,
    env: {
      ...process.env,
      TANIT_LAB_DIR: mkdtempSync(join(tmpdir(), 'tanit-')),
    },
    stdio: ['ignore', 'ignore', 'inherit'],
  },
)
let server, browser
try {
  server = await preview({
    preview: {
      host: '127.0.0.1',
      port: 4190,
      proxy: {
        '/api': { target: 'http://127.0.0.1:' + port, changeOrigin: true },
      },
    },
  })
  browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] })
  const page = await browser.newPage({ reducedMotion: 'reduce' })
  const errors = []
  page.on('pageerror', (e) => {
    errors.push(e.message)
    console.log(e.message)
  })
  await page.addInitScript(() =>
    localStorage.setItem('tanit-tour-v1', 'skipped'),
  )
  await page.goto(server.resolvedUrls.local[0])
  await page.locator('#skip-intro').click()
  for (let i = 0; i < 50; i++) {
    if (
      await fetch('http://127.0.0.1:' + port + '/api/health')
        .then((r) => r.ok)
        .catch(() => false)
    )
      break
    await page.waitForTimeout(250)
  }
  const button = (name) => page.getByRole('button', { name, exact: true })
  await page.route('**/api/presets', (route) => route.abort(), { times: 1 })
  await button('Simulation Lab').click()
  await page.getByText('Simulation engine offline').waitFor()
  await button('Reconnect').click()
  await page.getByText('Advanced solver').click()
  await page.getByLabel('minimum orbits', { exact: true }).fill('2')
  await page.getByLabel('maximum orbits', { exact: true }).fill('2')
  await button('Run Simulation').click()
  await page.getByText(/Python prediction · 2 orbits/).waitFor()
  await page.locator('.js-plotly-plot').first().waitFor()
  await button('Show full history').click()
  const scrub = page.locator('#lab-time')
  await scrub.press('Home')
  await page.getByLabel('Playback speed').selectOption('10')
  await page.locator('.science-plot').first().scrollIntoViewIfNeeded()
  await page.locator('.graph-cursor').first().waitFor()
  await page.locator('.lab .clock button').evaluate((b) => b.click())
  const readings = await page.evaluate(async () => {
    const samples = []
    for (let i = 0; i < 30; i++) {
      await new Promise(requestAnimationFrame)
      const marker = document.querySelector('.graph-cursor')
      if (marker)
        samples.push([
          performance.now(),
          document.querySelector('#lab-time').valueAsNumber,
          Number(marker.dataset.position) * 60,
        ])
    }
    return samples
  })
  assert.ok(
    readings.length > 10 &&
      readings.every(([, s, t]) => Math.abs(s - t) < 1e-6),
  )
  assert.ok(readings.at(-1)[1] > readings[0][1])
  console.log(
    'Lab samples, distinct frames, elapsed ms',
    readings.length,
    new Set(readings.map((v) => v[1])).size,
    Math.round(readings.at(-1)[0] - readings[0][0]),
  )
  await page.locator('.lab .clock button').evaluate((b) => b.click())
  const graph = page.locator('.science-plot .js-plotly-plot').first()
  await graph.locator('.legendtoggle').last().click()
  await page.waitForFunction(() => document.querySelector('.science-plot .js-plotly-plot').data.at(-1).visible === 'legendonly')
  const area = await graph.locator('.nsewdrag').boundingBox()
  await page.mouse.move(area.x + 2, area.y + 2)
  await page.mouse.down()
  await page.mouse.move(area.x + area.width / 2, area.y + area.height - 3,{steps:8})
  await page.mouse.up()
  await page.waitForFunction(()=>document.querySelector('.science-plot .js-plotly-plot').layout.xaxis.autorange===false)
  const view = () => graph.evaluate(el=>[el.layout.xaxis.range,el.data.at(-1).visible])
  const zoomed = await view()
  await page.locator('.lab .clock button').evaluate(b=>b.click())
  await page.waitForTimeout(400)
  await page.locator('.lab .clock button').evaluate(b=>b.click())
  assert.deepEqual(await view(),zoomed)
  console.log('Plotly zoom and legend persisted during playback')
  await scrub.press('End')
  await page.getByText(/Orbit 2 · 100.0% phase/).waitFor()
  await page
    .locator('.thermal-net')
    .getByRole('button', { name: /battery/ })
    .click()
  assert.match(
    await page.locator('.thermal-net b').innerText(),
    /battery .*W\/K · .* W (to|from) structure/,
  )
  await page.getByLabel('Chart time units').selectOption('s')
  await button('Temperature · °C').click()
  await button('Experiment Library').click()
  await page.getByLabel('Compare baseline').check()
  await page.getByLabel('Compare optimized').check()
  await button('Compare 2–4 experiments').click()
  await page.getByText('Final-orbit comparison').waitFor()
  await button('Parametric Studies').click()
  await button('Run study').click()
  await page.getByText('Grid · Margin').waitFor()
  await button('Optimization Studio').click()
  await button('Run optimization').waitFor()
  await button('High-Fidelity COMSOL').click()
  await page.getByText(/6.3 batch/).waitFor()
  await page
    .getByLabel('Temperature CSV')
    .setInputFiles('../comsol/level_c_battery_average.csv')
  await page.getByText('battery · imported COMSOL table').waitFor()
  await page.setViewportSize({ width: 390, height: 850 })
  await page.waitForTimeout(600)
  console.log(
    'Mobile overflow',
    await page.evaluate(() => document.body.scrollWidth - innerWidth),
  )
  assert.ok(await page.evaluate(() => document.body.scrollWidth <= innerWidth))
  const home = await fetch('http://127.0.0.1:' + port + '/')
  assert.ok(home.ok && (await home.text()).includes('TANIT'))
  assert.deepEqual(errors, [])
  console.log('Lab and real network run passed')
} finally {
  child.kill()
  await browser?.close()
  await server?.close()
}
