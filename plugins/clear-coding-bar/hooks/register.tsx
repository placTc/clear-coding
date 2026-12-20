import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register, ResolveInput } from 'claude-code'

import type { Bar, Settings } from '../types'

const DEFAULTS: Settings = { spec_review: 'parallel', spec_review_rounds: 2, auto_execute: true }
const MODES: Settings['spec_review'][] = ['parallel', 'sequential', 'off']
const ROUNDS: Settings['spec_review_rounds'][] = [1, 2, 3]
const INVALID = 'work/settings.json is invalid: run `work.py settings` from the clear-coding plugin for the exact error'
const USAGE = 'Usage: /clear-coding-settings [spec-review parallel|sequential|off | rounds 1|2|3 | auto-run on|off | show]'

const bar = atom({ plugin: 'clear-coding-bar', key: 'bar' } as const, { settings: DEFAULTS })
const isHidden = atom({ plugin: 'clear-coding-bar', key: 'isHidden' } as const, false)

// The file work.py reads: at the git root (a worktree's `.git` is a file), else the session root.
const pathOf = async ($: EngineInterface) => {
  const root = await $.session.root()
  const parts = root.split(/[\\/]/)
  for (let n = parts.length; n > 1; n--) {
    const dir = parts.slice(0, n).join('/')
    if (await $.fs.exists(`${dir}/.git`)) return `${dir}/work/settings.json`
  }

  return `${root}/work/settings.json`
}
const hiddenKey = async ($: EngineInterface) => `hidden:${await $.session.root()}`

// Strict on purpose: a file the bar can't fully understand is never rewritten.
const parse = (text: string): Settings | undefined => {
  let data: unknown
  try {
    data = JSON.parse(text)
  } catch {
    return undefined
  }
  if (typeof data !== 'object' || data === null || Array.isArray(data)) return undefined
  const s = { ...DEFAULTS, ...data }
  const isValid =
    Object.keys(s).length === 3 && // an unknown key would be dropped by a write
    MODES.includes(s.spec_review) &&
    ROUNDS.includes(s.spec_review_rounds) &&
    typeof s.auto_execute === 'boolean'

  return isValid ? s : undefined
}

const load = async ($: EngineInterface): Promise<Bar> => {
  const path = await pathOf($)
  if (!(await $.fs.exists(path))) return { settings: DEFAULTS }
  const settings = parse(await $.fs.read(path).catch(() => ''))

  return settings ? { settings } : { invalid: INVALID }
}

const refresh = async ($: EngineInterface) => {
  const loaded = await load($)
  const hidden = (await $.store.get(await hiddenKey($))) === true
  await update($, bar, () => loaded)
  await update($, isHidden, () => hidden)

  return loaded
}

// Re-reads the file right before writing, so an edit made since the last draw is never lost.
const change = async ($: EngineInterface, edit: (s: Settings) => Settings) => {
  const loaded = await load($)
  const changed = 'settings' in loaded ? { settings: edit(loaded.settings) } : loaded
  if ('settings' in changed) {
    const { settings } = changed
    await $.fs.write(await pathOf($), `${JSON.stringify(settings, Object.keys(settings).sort(), 2)}\n`)
  }
  await update($, bar, () => changed)

  return changed
}

const setHidden = async ($: EngineInterface, hidden: boolean) => {
  await $.store.set(await hiddenKey($), hidden)
  await update($, isHidden, () => hidden)
}

const after = <T,>(list: T[], value: T) => list[(list.indexOf(value) + 1) % list.length] ?? value
const onOff = (b: boolean) => (b ? 'on' : 'off')
const describe = (loaded: Bar) =>
  'settings' in loaded
    ? `Spec review: ${loaded.settings.spec_review} x${loaded.settings.spec_review_rounds}. Run plan after approve: ${onOff(loaded.settings.auto_execute)}.`
    : loaded.invalid

// One bar for both places it is drawn; reading `bar` subscribes the drawing, so a press redraws it.
// `hide` only where there is a band to hide.
const drawBar = async ($: EngineInterface, e: ResolveInput, hide?: () => unknown) => {
  const loaded = await read($, bar)
  const { Box, Button, Text } = $.ui.resolve(e)
  const hideButton = hide && <Button key="hide" label="hide" dimColor onPress={hide} />

  if (!('settings' in loaded)) {
    return (
      <Box gap={1}>
        <Text color="warning">{loaded.invalid}</Text>
        {hideButton}
      </Box>
    )
  }
  const s = loaded.settings

  return (
    <Box gap={1}>
      <Text dimColor>clear-coding  Spec review:</Text>
      <Button key="review" label={s.spec_review} onPress={() => change($, x => ({ ...x, spec_review: after(MODES, x.spec_review) }))} />
      <Text dimColor>x</Text>
      <Button
        key="rounds"
        label={String(s.spec_review_rounds)}
        onPress={() => change($, x => ({ ...x, spec_review_rounds: after(ROUNDS, x.spec_review_rounds) }))}
      />
      <Text dimColor> Run plan after approve:</Text>
      <Button key="auto" label={onOff(s.auto_execute)} onPress={() => change($, x => ({ ...x, auto_execute: !x.auto_execute }))} />
      {hideButton}
    </Box>
  )
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'clear-coding-settings',
      description: 'Show or set clear-coding settings (work/settings.json)',
      argumentHint: '[spec-review parallel|sequential|off | rounds 1|2|3 | auto-run on|off | show]',
    })
    await refresh($)

    return next(e)
  })

  // The model, work.py or a person may have edited the file during the turn.
  on('turn.complete', async ($, e, next) => {
    await refresh($)

    return next(e)
  })

  on('command.run', { command: 'clear-coding-settings' }, async ($, e) => {
    const [what = '', value = '', extra] = e.args.trim().split(/\s+/)
    if (extra !== undefined) return { text: USAGE }
    if (what === '') return { text: describe(await refresh($)) }
    if (what === 'show' && value === '') {
      await setHidden($, false)
      await refresh($)

      return { text: 'Settings band shown.' }
    }
    const mode = MODES.find(m => m === value)
    const rounds = ROUNDS.find(r => String(r) === value)
    const isOn = value === 'on' ? true : value === 'off' ? false : undefined
    const set =
      what === 'spec-review' && mode !== undefined
        ? { edit: (s: Settings) => ({ ...s, spec_review: mode }), said: `Spec review: ${mode}.` }
        : what === 'rounds' && rounds !== undefined
          ? { edit: (s: Settings) => ({ ...s, spec_review_rounds: rounds }), said: `Spec review rounds: ${rounds}.` }
          : what === 'auto-run' && isOn !== undefined
            ? { edit: (s: Settings) => ({ ...s, auto_execute: isOn }), said: `Run plan after approve: ${value}.` }
            : undefined
    if (set === undefined) return { text: USAGE }
    const changed = await change($, set.edit)

    return { text: 'settings' in changed ? set.said : changed.invalid }
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey || (await read($, isHidden))) return next(e)

    return drawBar($, e, () => setHidden($, true))
  })

  // The same bar in the command's output row: the band is not raised in VS Code, this row is.
  on('ui.render', { component: 'CommandOutput', props: { command: 'clear-coding-settings' } }, async ($, e, next) => {
    const isBarRun = e.props.args.trim() === '' || e.props.args.trim() === 'show'

    return isBarRun && !e.props.isErrored ? drawBar($, e) : next(e)
  })
}
