// The arrows walk the options of the period field (Dashboard 08 §7); each option carries `data-option`.

const STEPS: Record<string, number> = { ArrowDown: 1, ArrowUp: -1 }

const optionsOf = (root: HTMLElement): HTMLElement[] => [...root.querySelectorAll<HTMLElement>('[data-option]:not(:disabled)')]

/** ↑ and ↓ over the list. The grid of months counts as one stop: inside it, PeriodMonths answers first. */
export function moveInList(event: KeyboardEvent): void {
  const step = STEPS[event.key]
  const root = event.currentTarget as HTMLElement
  const from = (event.target as HTMLElement).closest<HTMLElement>('[data-option]')
  if (event.defaultPrevented || !step || !from) return

  const options = optionsOf(root)
  let index = options.indexOf(from) + step
  while (from.dataset.month && options[index]?.dataset.month) index += step
  event.preventDefault()
  options[index]?.focus()
}
