import { expect, test } from 'claude-code/testing'
import type { Engine } from 'claude-code/testing'
import type { On } from 'claude-code'

const FILE = '/proj/work/settings.json'
const BAND = {
  plugin: 'clear-coding-bar',
  component: 'AbovePrompt',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 10,
    bodyColumns: 100,
    scroll: { offset: 0, bodyRows: 10 },
    view: {},
  },
} as const
const SURFACES = ['terminal', 'vscode', 'desktop', 'mobile'] as const
const ROW = (args: string, text: string) =>
  ({
    plugin: 'clear-coding-bar',
    component: 'CommandOutput',
    props: { command: 'clear-coding-settings', args, text, isErrored: false },
  }) as const
const START = { cwd: '/proj', surface: 'terminal', isInteractive: true } as const
const fileOf = (s: object) => `${JSON.stringify(s, Object.keys(s).sort(), 2)}\n`

// Nothing sits beneath the plugin: these hooks stand for the engine, with an in-memory disk.
const world = (on: On, files: Record<string, string> = {}, store: Record<string, unknown> = {}, root = '/proj') => {
  const disk = new Map(Object.entries(files))
  const writes: string[] = []
  const kept = new Map(Object.entries(store))
  on('store.get', (_, e) => ({ value: kept.get(e.key) }))
  on('store.set', (_, e) => {
    kept.set(e.key, e.value)

    return { value: undefined }
  })
  on('session.root', () => ({ value: root }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('turn.complete', () => ({ text: '' }))
  on('command.register', (_, e) => ({ value: { command: e.name } }))
  on('fs.exists', (_, e) => ({ value: disk.has(e.path) }))
  on('fs.read', (_, e) => {
    const text = disk.get(e.path)

    return text === undefined ? { deny: 'ENOENT' } : { value: text }
  })
  on('fs.write', (_, e) => {
    disk.set(e.path, e.text)
    writes.push(e.path)

    return { value: undefined }
  })

  return { disk, writes, kept }
}

const run = ($: Engine, args: string) =>
  $.command.run({
    command: 'clear-coding-settings',
    args,
    origin: { kind: 'composer' },
    presentation: { isFullscreen: false, columns: 100 },
  })

test('defaults show when there is no file, on every surface', async ($, on) => {
  const { writes } = world(on)
  await $.session.start(START)

  for (const surface of SURFACES) {
    const ui = await $.ui.mount({ ...BAND, surface })
    const texts = (await ui.findAll({})).map(el => el.text).filter(Boolean)
    expect(texts).toContain('parallel')
    expect((await ui.find({ key: 'review' }))?.text).toBe('parallel')
    expect((await ui.find({ key: 'rounds' }))?.text).toBe('2')
    expect((await ui.find({ key: 'auto' }))?.text).toBe('on')
    expect((await ui.find({ key: 'hide' }))?.text).toBe('hide')
    expect(await ui.find({ type: 'Text', text: /Spec review:/ })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /Run plan after approve:/ })).toBeDefined()
    await ui.unmount()
  }
  expect(writes).toEqual([])
})

for (const surface of ['terminal', 'vscode'] as const) {
  test(`each button writes the whole file, keys sorted, on ${surface}`, async ($, on) => {
    const { disk } = world(on)
    await $.session.start(START)
    const ui = await $.ui.mount({ ...BAND, surface })

    await ui.press({ key: 'review' })
    expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'sequential', spec_review_rounds: 2, auto_execute: true }))
    expect(disk.get(FILE)).toBe('{\n  "auto_execute": true,\n  "spec_review": "sequential",\n  "spec_review_rounds": 2\n}\n')
    expect((await ui.find({ key: 'review' }))?.text).toBe('sequential')
    await ui.press({ key: 'review' })
    expect((await ui.find({ key: 'review' }))?.text).toBe('off')
    await ui.press({ key: 'review' })
    expect((await ui.find({ key: 'review' }))?.text).toBe('parallel')

    await ui.press({ key: 'rounds' })
    expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'parallel', spec_review_rounds: 3, auto_execute: true }))
    await ui.press({ key: 'rounds' })
    expect((await ui.find({ key: 'rounds' }))?.text).toBe('1')

    await ui.press({ key: 'auto' })
    expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'parallel', spec_review_rounds: 1, auto_execute: false }))
    expect((await ui.find({ key: 'auto' }))?.text).toBe('off')
    await ui.unmount()
  })
}

test('a session started in a subfolder uses the file at the git root, as work.py does', async ($, on) => {
  const { disk } = world(on, { '/proj/.git': 'gitdir: /elsewhere\n', [FILE]: '{"spec_review": "off"}' }, {}, '/proj/sub')
  await $.session.start({ ...START, cwd: '/proj/sub' })
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect((await ui.find({ key: 'review' }))?.text).toBe('off')

  await ui.press({ key: 'review' })
  expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'parallel', spec_review_rounds: 2, auto_execute: true }))
  expect(disk.has('/proj/sub/work/settings.json')).toBe(false)
  await ui.unmount()
})

test('a button keeps an edit made on disk since the band was drawn', async ($, on) => {
  const { disk } = world(on)
  await $.session.start(START)
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  disk.set(FILE, '{"spec_review_rounds": 3}')

  await ui.press({ key: 'auto' })
  expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'parallel', spec_review_rounds: 3, auto_execute: false }))
  await ui.unmount()
})

test('a press after the file went invalid writes nothing and shows the error', async ($, on) => {
  const { disk, writes } = world(on)
  await $.session.start(START)
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  disk.set(FILE, '{"auto_execute": 1}')

  await ui.press({ key: 'auto' })
  expect(writes).toEqual([])
  expect(disk.get(FILE)).toBe('{"auto_execute": 1}')
  expect((await ui.find({ type: 'Text', text: /invalid/ }))?.text).toMatch(/^work\/settings.json is invalid/)
  await ui.unmount()
})

test('a file edited by hand shows after the turn', async ($, on) => {
  const { disk } = world(on)
  await $.session.start(START)
  disk.set(FILE, '{"spec_review": "off"}')
  await $.turn.complete({ answer: '', durationMs: 1, isAborted: false, turnId: 't1', reason: 'answer' })

  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect((await ui.find({ key: 'review' }))?.text).toBe('off')
  await ui.unmount()
})

for (const [name, text] of [
  ['bad JSON', '{"spec_review": '],
  ['a bad value', '{"spec_review": "twice"}'],
  ['rounds as a string', '{"spec_review_rounds": "2"}'],
  ['an unknown key', '{"spec_review": "off", "extra": 1}'],
  ['an array', '[]'],
] as const) {
  test(`an invalid file (${name}) is shown and never overwritten`, async ($, on) => {
    const { disk, writes } = world(on, { [FILE]: text })
    await $.session.start(START)

    for (const surface of ['terminal', 'vscode'] as const) {
      const ui = await $.ui.mount({ ...BAND, surface })
      const shown = await ui.find({ type: 'Text', text: /invalid/ })
      expect(shown?.text).toBe('work/settings.json is invalid: run `work.py settings` from the clear-coding plugin for the exact error')
      expect(await ui.find({ key: 'review' })).toBeUndefined()
      await ui.unmount()
    }
    const said = await run($, 'rounds 3')
    expect(said.text).toMatch(/invalid/)
    expect(writes).toEqual([])
    expect(disk.get(FILE)).toBe(text)
  })
}

test('hide persists per project across sessions; show brings it back', async ($, on) => {
  const { kept } = world(on)
  await $.session.start(START)
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  await ui.press({ key: 'hide' })
  expect(await ui.find({ key: 'review' })).toBeUndefined()
  expect(kept.get('hidden:/proj')).toBe(true)
  await ui.unmount()

  const said = await run($, 'show')
  expect(said.text).toBe('Settings band shown.')
  expect(kept.get('hidden:/proj')).toBe(false)
  const again = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect((await again.find({ key: 'review' }))?.text).toBe('parallel')
  await again.unmount()
})

test('a new session starts hidden when the project was hidden before', async ($, on) => {
  world(on, {}, { 'hidden:/proj': true })
  await $.session.start(START)

  for (const surface of ['terminal', 'vscode'] as const) {
    const ui = await $.ui.mount({ ...BAND, surface })
    expect(await ui.find({ key: 'hide' })).toBeUndefined()
    await ui.unmount()
  }
})

test('the band yields to a survey', async ($, on) => {
  world(on)
  await $.session.start(START)
  const ui = await $.ui.mount({ ...BAND, props: { ...BAND.props, hasSurvey: true }, surface: 'terminal' })
  expect(await ui.find({ key: 'review' })).toBeUndefined()
  await ui.unmount()
})

test('the slash command shows and sets each key', async ($, on) => {
  const { disk } = world(on)
  await $.session.start(START)

  expect((await run($, '')).text).toBe('Spec review: parallel x2. Run plan after approve: on.')
  expect(disk.has(FILE)).toBe(false)

  expect((await run($, 'spec-review off')).text).toBe('Spec review: off.')
  expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'off', spec_review_rounds: 2, auto_execute: true }))

  expect((await run($, 'rounds 1')).text).toBe('Spec review rounds: 1.')
  expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'off', spec_review_rounds: 1, auto_execute: true }))

  expect((await run($, 'auto-run off')).text).toBe('Run plan after approve: off.')
  expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'off', spec_review_rounds: 1, auto_execute: false }))

  expect((await run($, '')).text).toBe('Spec review: off x1. Run plan after approve: off.')
  expect((await run($, 'rounds 4')).text).toMatch(/^Usage:/)
  expect((await run($, 'spec-review')).text).toMatch(/^Usage:/)
  expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'off', spec_review_rounds: 1, auto_execute: false }))

  const ui = await $.ui.mount({ ...BAND, surface: 'vscode' })
  expect((await ui.find({ key: 'review' }))?.text).toBe('off')
  await ui.unmount()
})

for (const surface of SURFACES) {
  test(`the command's output row draws the bar and its buttons write the file, on ${surface}`, async ($, on) => {
    const { disk } = world(on)
    await $.session.start(START)
    const said = await run($, '')
    const ui = await $.ui.mount({ ...ROW('', said.text ?? ''), surface })
    expect((await ui.find({ key: 'review' }))?.text).toBe('parallel')
    expect(await ui.find({ key: 'hide' })).toBeUndefined() // no band to hide from a transcript row

    await ui.press({ key: 'review' })
    expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'sequential', spec_review_rounds: 2, auto_execute: true }))
    expect((await ui.find({ key: 'review' }))?.text).toBe('sequential')
    await ui.press({ key: 'rounds' })
    expect((await ui.find({ key: 'rounds' }))?.text).toBe('3')
    await ui.press({ key: 'auto' })
    expect((await ui.find({ key: 'auto' }))?.text).toBe('off')
    expect(disk.get(FILE)).toBe(fileOf({ spec_review: 'sequential', spec_review_rounds: 3, auto_execute: false }))
    await ui.unmount()
  })
}

test("a press in the output row redraws the band too, and 'show' draws the bar", async ($, on) => {
  world(on)
  await $.session.start(START)
  const band = await $.ui.mount({ ...BAND, surface: 'terminal' })
  const row = await $.ui.mount({ ...ROW('show', 'Settings band shown.'), surface: 'terminal' })
  await row.press({ key: 'auto' })
  expect((await band.find({ key: 'auto' }))?.text).toBe('off')
  await row.unmount()
  await band.unmount()
})

test('an invalid file shows in the output row with no buttons and is never written', async ($, on) => {
  const { writes } = world(on, { [FILE]: '{"spec_review": "twice"}' })
  await $.session.start(START)
  for (const surface of ['terminal', 'vscode'] as const) {
    const said = await run($, '')
    const ui = await $.ui.mount({ ...ROW('', said.text ?? ''), surface })
    expect((await ui.find({ type: 'Text', text: /invalid/ }))?.text).toMatch(/^work\/settings.json is invalid: run `work.py settings`/)
    expect(await ui.find({ type: 'Button' })).toBeUndefined()
    await ui.unmount()
  }
  expect(writes).toEqual([])
})

test('a text setting keeps its text row: no bar is drawn for it', async ($, on) => {
  world(on)
  await $.session.start(START)
  const said = await run($, 'rounds 3')
  for (const surface of ['terminal', 'vscode'] as const) {
    const ui = await $.ui.mount({ ...ROW('rounds 3', said.text ?? ''), surface })
    expect(await ui.find({ key: 'review' })).toBeUndefined()
    await ui.unmount()
  }
})
