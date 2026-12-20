// The shape of <project>/work/settings.json; work.py reads the same file.
export type Settings = {
  spec_review: 'parallel' | 'sequential' | 'off'
  spec_review_rounds: 1 | 2 | 3
  auto_execute: boolean
}

// What the bar shows: the file's settings (defaults filled in), or why it can't.
export type Bar = { settings: Settings } | { invalid: string }

declare module 'claude-code' {
  interface PluginState {
    'clear-coding-bar': { bar: Bar; isHidden: boolean }
  }
}
