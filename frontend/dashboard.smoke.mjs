// Optional integration suite. Supply a local Playwright package with PLAYWRIGHT_PATH.
import { createRequire } from 'node:module'
import { strict as assert } from 'node:assert'
import { preview } from 'vite'
const { chromium } = createRequire(import.meta.url)(
  process.env.PLAYWRIGHT_PATH || 'playwright',
)
const server = await preview({ preview: { host: '127.0.0.1', port: 4186 } })
let browser
try {
  browser = await chromium.launch({
    headless: true,
    args: ['--enable-unsafe-swiftshader'],
  })
  const url = server.resolvedUrls.local[0]
  const early = await browser.newPage()
  let unblockEntry
  const entryGate = new Promise((resolve) => {
    unblockEntry = resolve
  })
  const entryPattern = '**/assets/index-*.js'
  await early.route(
    entryPattern,
    async (route) => {
      await entryGate
      await route.abort()
    },
    { times: 1 },
  )
  await early.goto(url, { waitUntil: 'commit' })
  await early.locator('#skip-intro').click()
  await early.getByText('Waiting for the workspace...').waitFor()
  assert.equal(await early.locator('#root').innerHTML(), '')
  unblockEntry()
  await early.getByText('Unable to load TANIT.', { exact: false }).waitFor()
  await early.getByText('Retry initialization').click()
  await early.locator('dialog.tour').waitFor({ timeout: 12000 })
  await early.close()
  console.log('Pre-React skip and application entry retry passed')
  const launch = await browser.newPage({
    viewport: { width: 1366, height: 768 },
  })
  const intro = launch.locator('#startup')
  const errors = []
  launch.on('pageerror', (e) => errors.push(e.message))
  const elapsed = () =>
    intro.evaluate((el) => performance.now() - Number(el.dataset.start))
  await launch.goto(url, { waitUntil: 'domcontentloaded' })
  await intro.waitFor()
  assert.equal(await launch.locator('h1').isVisible(), false)
  await launch.locator('#skip-intro').waitFor()
  await launch
    .locator('#startup-status')
    .getByText('Initializing simulation workspace...')
    .waitFor()
  if (process.env.QA_SCREENSHOTS)
    await launch.screenshot({ path: '../.checkpoints/tanit-startup.png' })
  await launch
    .locator('#startup-status')
    .getByText('Preparing scientific workspace...')
    .waitFor()
  assert.equal(await launch.locator('dialog.tour').count(), 0)
  await launch.locator('#startup[data-exit]').waitFor()
  assert.equal(await launch.locator('dialog.tour').count(), 0)
  await intro.waitFor({ state: 'hidden' })
  const duration = await elapsed()
  assert.ok(
    duration >= 7980 && duration < 10000,
    'Unexpected startup duration ' + duration,
  )
  await launch.locator('dialog.tour').getByText('Skip').click()
  await launch
    .getByRole('button', { name: 'Thermal Analysis', exact: true })
    .click()
  assert.equal(await intro.isVisible(), false)
  const clock = launch.locator('#time')
  await clock.press('ArrowRight')
  const time = await clock.inputValue()
  const started = await launch.evaluate(() => performance.timeOrigin)
  await launch.getByRole('button', { name: 'Help', exact: true }).click()
  await launch.getByRole('button', { name: 'Replay Startup' }).click()
  await intro.waitFor()
  await launch.keyboard.press('Escape')
  await intro.waitFor({ state: 'hidden' })
  assert.equal(await launch.locator('h1').innerText(), 'Thermal Analysis')
  assert.equal(await clock.inputValue(), time)
  assert.equal(await launch.evaluate(() => performance.timeOrigin), started)
  let unblock
  const waiting = new Promise((resolve) => {
    unblock = resolve
  })
  await launch.route('**/mission.json', async (route) => {
    await waiting
    await route.continue()
  })
  await launch.reload({ waitUntil: 'domcontentloaded' })
  await intro.waitFor()
  await launch.locator('#skip-intro').click()
  assert.equal(await launch.locator('h1').isVisible(), false)
  await launch.getByText('Initializing simulation workspace...').waitFor()
  unblock()
  await intro.waitFor({ state: 'hidden' })
  assert.ok((await elapsed()) < 7000)
  assert.equal(await launch.locator('dialog.tour').count(), 0)
  assert.deepEqual(errors, [])
  await clock.press('Home')
  await launch.getByTitle('Play simulation').click()
  const samples = await launch.evaluate(async () => {
    const slider = document.querySelector('#time')
    const readings = []
    for (let i = 0; i < 20; i++) {
      await new Promise(requestAnimationFrame)
      const pct = (slider.valueAsNumber / Number(slider.max)) * 100
      const fill = parseFloat(document.querySelector('.fill').style.width)
      const label = parseFloat(
        document.querySelector('.percentage').textContent,
      )
      readings.push({ pct, fill, label })
    }
    return readings
  })
  assert.ok(
    samples.every(
      ({ pct, fill, label }, i) =>
        Math.abs(pct - fill) < 0.001 &&
        Math.abs(pct - label) < 0.051 &&
        (!i || samples[i - 1].pct <= pct),
    ),
  )
  console.log(
    'Distinct positions per 20 frames',
    new Set(samples.map((s) => s.pct)).size,
  )
  assert.ok(samples.at(-1).pct > samples[0].pct)
  await launch.getByTitle('Pause simulation').click()
  await clock.press('End')
  await clock.press('ArrowLeft')
  await launch.getByTitle('Play simulation').click()
  await launch.getByTitle('Replay orbit').waitFor({ timeout: 5000 })
  assert.equal(await launch.locator('.percentage').textContent(), '100%')
  await launch.getByTitle('Replay orbit').click()
  await launch.getByTitle('Pause simulation').click()
  assert.ok(Number(await clock.inputValue()) < 500)
  await launch.getByRole('button',{name:'Loop',exact:true}).click()
  await clock.press('End')
  await clock.press('ArrowLeft')
  await launch.getByTitle('Play simulation').click()
  await launch.waitForFunction(()=>document.querySelector('#time').valueAsNumber<300)
  await launch.getByTitle('Pause simulation').click()
  await launch.getByRole('button',{name:'Restart',exact:true}).click()
  assert.equal(await clock.inputValue(),'0')
  await launch.getByRole('button',{name:'Help',exact:true}).click()
  await launch.getByRole('button',{name:/Graph animations/}).click()
  await launch.waitForFunction(()=>document.documentElement.dataset.motion==='off')
  assert.equal(await launch.evaluate(()=>localStorage.getItem('tanit-motion')),'off')
  await launch.close()
  console.log(
    'Launch duration (ms)',
    duration,
    'Replay, Escape, refresh and delayed data passed',
  )
  const init = await browser.newPage({
    reducedMotion: 'reduce',
    viewport: { width: 390, height: 800 },
  })
  let release
  const gate = new Promise((resolve) => {
    release = resolve
  })
  await init.route('**/mission.json', async (route) => {
    await gate
    await route.fulfill({ status: 503, body: 'Unavailable' })
  })
  await init.goto(server.resolvedUrls.local[0], {
    waitUntil: 'domcontentloaded',
  })
  await init
    .getByText('Initializing simulation workspace...', { exact: true })
    .waitFor()
  assert.equal(
    await init
      .locator('.plasma')
      .evaluate((el) => getComputedStyle(el).animationName),
    'none',
  )
  assert.equal(await init.title(), 'TANIT — Orbital Thermal Intelligence')
  if (process.env.QA_SCREENSHOTS)
    await init.screenshot({ path: '../.checkpoints/tanit-init.png' })
  release()
  await init.getByRole('alert').waitFor()
  await init.unroute('**/mission.json')
  await init.getByRole('button', { name: 'Retry initialization' }).click()
  await init.getByRole('heading', { name: 'Overview', exact: true }).waitFor()
  await init.close()
  console.log('Initialization, reduced motion and retry passed')
  for (const width of [1460, 1024, 390]) {
    const page = await browser.newPage({
      viewport: { width, height: 920 },
      reducedMotion: 'reduce',
    })
    page.setDefaultTimeout(12000)
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))
    page.on('console', (e) => {
      if (e.type() === 'error') errors.push(e.text())
    })
    await page.goto(server.resolvedUrls.local[0])
    const tour = page.locator('dialog.tour')
    await tour.waitFor()
    if (process.env.QA_SCREENSHOTS)
      await page.screenshot({ path: '../.checkpoints/start-' + width + '.png' })
    assert.equal(await tour.locator('h2').innerText(), 'Define the mission')
    await page.keyboard.press('ArrowRight')
    await page.keyboard.press('ArrowLeft')
    await tour.getByText('Define the mission').waitFor()
    for (let i = 1; i <= 7; i++) {
      await tour.getByText('Guided tour · ' + i + ' of 7').waitFor()
      assert.equal(await page.locator('[data-tour-active=true]').count(), 1)
      assert.equal(
        await page.evaluate(
          () => document.activeElement.closest('dialog') !== null,
        ),
        true,
      )
      const box = await tour.boundingBox()
      assert.ok(
        box.x >= 0 &&
          box.x + box.width <= width &&
          box.y >= 0 &&
          box.y + box.height <= 920,
      )
      if (i === 3 && process.env.QA_SCREENSHOTS)
        await page.screenshot({
          path: '../.checkpoints/tour-' + width + '.png',
        })
      await tour
        .getByRole('button', { name: i === 7 ? 'Finish' : 'Next' })
        .click()
    }
    await page.getByRole('button', { name: 'Help', exact: true }).click()
    await page.getByRole('button', { name: 'Guided tour', exact: true }).click()
    await page.keyboard.press('Escape')
    await tour.waitFor({ state: 'detached' })
    await page.getByRole('button', { name: 'Help', exact: true }).click()
    await page.getByRole('button', { name: 'Guided tour', exact: true }).click()
    await tour.getByText('Skip').click()
    await page.reload()
    await page.locator('h1').waitFor()
    assert.equal(await tour.count(), 0)
    console.log(width, 'Tour navigation, keyboard, restart and storage passed')
    await page.locator('.view canvas').first().waitFor()
    await page.waitForTimeout(900)
    if (process.env.QA_SCREENSHOTS)
      await page.screenshot({
        path: '../.checkpoints/overview-' + width + '.png',
      })
    const about = page.getByRole('button', { name: 'About Simulations' })
    await about.focus()
    await page
      .getByRole('tooltip')
      .filter({ hasText: 'sensitivity evaluations' })
      .waitFor()
    await about.press('Escape')
    assert.equal(await about.getAttribute('aria-expanded'), 'false')
    const titleSize = await page
      .locator('h1')
      .evaluate((el) => parseFloat(getComputedStyle(el).fontSize))
    const metricSize = await page
      .locator('.findings .number')
      .first()
      .evaluate((el) => parseFloat(getComputedStyle(el).fontSize))
    assert.ok(
      titleSize >= 32 &&
        titleSize <= 40 &&
        metricSize >= 40 &&
        metricSize <= 56,
    )
    assert.equal(await page.locator('.findings .metric').count(), 5)
    await page.locator('#time').press('Home')
    await page.locator('#time').press('ArrowRight')
    const upper = page
      .locator('.chart')
      .first()
      .getByRole('button', { name: /Upper limit/ })
    await upper.click()
    assert.equal(await upper.getAttribute('aria-pressed'), 'true')
    await upper.click()
    await page.getByTitle('Play simulation').click()
    await page.waitForFunction(
      () => Number(document.querySelector('#time').value) > 60,
    )
    await page.getByTitle('Pause simulation').click()
    const paused = await page.locator('#time').inputValue()
    if (process.env.QA_SCREENSHOTS)
      await page
        .locator('.clock')
        .screenshot({ path: '../.checkpoints/flux-' + width + '.png' })
    assert.equal(await page.locator('#time').inputValue(), paused)
    await page.getByRole('button', { name: 'Thermal', exact: true }).click()
    await page.locator('.scale').waitFor()
    await page.getByTitle('Expand Battery · final orbits').click()
    await page.locator('dialog svg[role="img"]').waitFor()
    await page.locator('dialog').getByTitle('Zoom in').click()
    await page.locator('dialog').getByTitle('Zoom out').click()
    await page.keyboard.press('Escape')
    await page.getByRole('button', { name: 'Layout', exact: true }).click()
    await page.getByTitle('Later', { exact: true }).first().click()
    await page.reload()
    await page.locator('h2').first().waitFor()
    assert.equal(await page.locator('h2').first().textContent(), 'Spacecraft')
    await page.getByRole('button', { name: 'Layout', exact: true }).click()
    await page.getByText('Reset layout').click()
    for (const title of [
      'Overview',
      'Orbital Mechanics',
      'Thermal Analysis',
      'Passive Optimization',
      'Scientific Verification',
      'Research & Guide',
    ]) {
      if (width < 620) await page.getByTitle('Toggle sidebar').click()
      await page.getByRole('button', { name: title, exact: true }).click()
      await page.getByRole('heading', { name: title, exact: true }).waitFor()
      await page.locator('.chart svg[role="img"],.matrix').first().waitFor()
      assert.equal(
        await page.evaluate(() => document.body.scrollWidth <= innerWidth),
        true,
        title + ' overflow',
      )
      await page.evaluate(() => document.fonts.ready)
      const clipping = await page.evaluate(() =>
        [
          ...document.querySelectorAll(
            '.metric,article,.guide section,.clock,.heading',
          ),
        ]
          .filter((el) => el.scrollWidth > el.clientWidth + 2)
          .map((el) => el.dataset.widget || el.className),
      )
      assert.deepEqual(clipping, [])
      if (['Scientific Verification', 'Research & Guide'].includes(title)) {
        const panel = page.locator('.level-c')
        assert.match(
          await panel.innerText(),
          /Completed — Preliminary 3D Thermal Assessment/,
        )
        assert.match(await panel.innerText(), /35,475/)
        await panel.locator('summary').click()
        assert.match(await panel.innerText(), /0.12284 K/)
        await panel.locator('summary').click()
      }
      if (process.env.QA_SCREENSHOTS) {
        await page.waitForTimeout(350)
        await page.screenshot({
          path: '../.checkpoints/' + title.split(' ')[0] + '-' + width + '.png',
          fullPage: width > 1000 && title !== 'Research & Guide',
        })
      }
      const contrast = await page.evaluate(() => {
        const light = (rgb) =>
          rgb
            .map((v) => v / 255)
            .map((v) =>
              v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4,
            )
            .reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0)
        const targets = [
          ...document.querySelectorAll(
            'h1,h2,.metric-label,.compare,.number,.unit,.row b,.axis-title,.guide p,.chart-axis span,.explain summary,footer,small',
          ),
        ]
        return Math.min(
          ...targets
            .filter((el) => el.getClientRects().length)
            .map(
              (el) =>
                (light(
                  getComputedStyle(el)
                    .color.match(/\d+/g)
                    .slice(0, 3)
                    .map(Number),
                ) +
                  0.05) /
                (light([20, 36, 58]) + 0.05),
            ),
        )
      })
      console.log('Contrast against navy reference', contrast.toFixed(2))
      assert.ok(contrast >= 4.5)
      if (title === 'Research & Guide') {
        if (process.env.QA_SCREENSHOTS)
          await page.screenshot({
            path: '../.checkpoints/report-' + width + '.png',
          })
        await page.getByRole('link', { name: 'Glossary', exact: true }).click()
        await page.getByRole('searchbox').fill('rmse')
        assert.equal(await page.locator('#glossary dt').count(), 1)
        await page.getByRole('searchbox').fill('no matching word')
        assert.equal(await page.locator('#glossary dt').count(), 0)
        await page.getByRole('searchbox').clear()
        assert.ok((await page.locator('#glossary dt').count()) >= 20)
        await page.getByText('Explore the 3D orbit').click()
        await page
          .locator('h1')
          .getByText('Orbital Mechanics')
          .or(page.locator('h1', { hasText: 'Orbital Mechanics' }))
          .first()
          .waitFor()
        if (width < 620) await page.getByTitle('Toggle sidebar').click()
        await page
          .getByRole('button', { name: 'Overview', exact: true })
          .click()
        await page.locator('.intro summary').click()
        await page.getByText('Research methodology').click()
        await page.locator('.guide').waitFor()
      } else {
        const charts = page.locator(
          'article:has(.chart),article:has(.matrix),article:has(.tornado)',
        )
        assert.equal(
          await charts.count(),
          await charts.locator('.explain').count(),
        )
        const sample = page.locator('.sample').first()
        await sample.focus()
        await sample.press('Home')
        const first = await sample.getAttribute('aria-valuetext')
        await sample.press('ArrowRight')
        assert.notEqual(await sample.getAttribute('aria-valuetext'), first)
        if (title === 'Passive Optimization') {
          const cells = page.locator('.matrix').first().getByRole('button')
          await cells.first().focus()
          await page.keyboard.press('ArrowRight')
          assert.ok(
            await cells.nth(1).evaluate((el) => el === document.activeElement),
          )
        }
        const note = page.locator('.explain > summary').first()
        await note.focus()
        await page.keyboard.press('Enter')
        await page.locator('.explain[open]').first().waitFor()
      }
      assert.equal(
        await page
          .locator('footer')
          .getByText('Developed by Mouath Chouchane', { exact: true })
          .count(),
        1,
      )
      console.log(width, title, await page.locator('article').count())
    }
    assert.deepEqual(errors, [])
    await page.close()
  }
} finally {
  await browser?.close()
  await server.close()
}
