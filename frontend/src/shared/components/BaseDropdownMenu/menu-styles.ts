// Shared by BaseDropdownMenuItem and BaseDropdownMenuRadioItem, so the two kinds
// of item never look different (UI-02 §10.2).
export const menuItemClasses = [
  'group relative flex min-h-11 w-full cursor-default items-center gap-3 rounded-md px-3',
  'text-left text-sm text-text outline-none select-none',
  'data-highlighted:bg-surface-subtle',
  // The highlight alone is 1.07:1 on white: keyboard focus also gets an inner outline (D4)
  'focus-visible:ring-2 focus-visible:ring-focus-border focus-visible:ring-inset',
  // Disabled items stay focusable (D2): the highlight still shows where the focus is
  'aria-disabled:cursor-not-allowed aria-disabled:opacity-60',
]

export const menuIconClasses = 'size-4 shrink-0 text-text-muted group-data-highlighted:text-text-body'

/** Same look as the BaseField label, in text-muted because it is secondary (§10.3). */
export const menuLabelClasses = 'px-3 pt-2 pb-1 text-xs font-semibold tracking-wider text-text-muted uppercase'
