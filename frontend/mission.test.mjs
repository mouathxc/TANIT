import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  move,
  nearest,
  parseMission,
  performanceSummary,
} from './src/mission.ts'
const data = JSON.parse(
  readFileSync(new URL('./public/mission.json', import.meta.url)),
)
test('reorder in either direction, reject unknown handles', () => {
  const ids = ['a', 'b', 'c']
  assert.deepEqual(move(ids, 'c', 'a'), ['c', 'a', 'b'])
  assert.deepEqual(move(ids, 'a', 'c'), ['b', 'c', 'a'])
  assert.equal(move(ids, 'z', 'c'), ids)
})
test('playback clamps and uses closest sample', () => {
  assert.deepEqual(
    [-3, 2, 8, 100].map((t) => nearest([0, 3, 11], t)),
    [0, 1, 2, 2],
  )
})
test('snapshot version and complete curves', () => {
  assert.equal(parseMission(data), data)
  assert.throws(() => parseMission({ ...data, version: 2 }))
  assert.throws(() =>
    parseMission({ ...data, curves: { ...data.curves, base: {} } }),
  )
})

import { tourSteps, notes, glossary, findings } from './src/learning.ts'
test('research notes cite files in the actual snapshot and glossary', () => {
  const help = notes(data)
  assert.equal(Object.keys(help).length, 20)
  for (const [files, , , , term] of Object.values(help)) {
    assert.ok(term in glossary)
    for (const path of files.split(' · ')) {
      if (path.startsWith('src/')) continue
      assert.ok(data.sources[path] || data.sources['results/' + path], path)
    }
  }
})
test('seven tour steps present the saved battery ranges', () => {
  const steps = tourSteps(data)
  const summary = findings(data)
  assert.deepEqual(
    steps.map((s) => s.page),
    [0, 1, 2, 2, 2, 3, 4],
  )
  assert.ok(steps[4].text.includes(summary.before))
  assert.ok(steps[5].text.includes(summary.after))
})

test('overview changes agree with the actual final-orbit samples', () => {
  const result = performanceSummary(data)
  const a = data.curves.base.T_battery_C,
    b = data.curves.best.T_battery_C
  const swing = (xs) => Math.max(...xs) - Math.min(...xs)
  assert.equal(result.improvement, Math.min(...b) - Math.min(...a))
  assert.equal(result.reduction, 100 * (1 - swing(b) / swing(a)))
  assert.equal(result.simulations, 223)
  assert.equal(
    result.additional,
    data.configs.optimized_design.nominal_performance.additional_heating_W,
  )
  const more = performanceSummary({
    ...data,
    cases: [...data.cases, data.cases[0]],
  })
  assert.equal(more.simulations, result.simulations + 1)
})
