// Shared by BaseDropdownMenuItem and BaseDropdownMenuRadioItem, so the two kinds
// of item never look different (UI-02 §10.2).
export const menuItemClasses = [
  // Transparent border by default: the highlight border does not move the content
  'group relative flex min-h-11 w-full cursor-pointer items-center gap-3 rounded-md border border-transparent px-3',
  'text-left text-sm text-text outline-none select-none transition-colors motion-reduce:transition-none',
  // Brand red at a low opacity, a matching border and the text in the brand color
  // (UI-02 revision 4; brand on this background is 4.86:1, primary would be 4.27:1)
  'data-highlighted:border-highlight-border data-highlighted:bg-highlight data-highlighted:text-brand',
  // The highlight alone has low contrast on white: keyboard focus also gets an inner outline (D4)
  'focus-visible:ring-2 focus-visible:ring-focus-border focus-visible:ring-inset',
  // Disabled items stay focusable (D2): the highlight still shows where the focus is
  'aria-disabled:cursor-not-allowed aria-disabled:opacity-60',
]

// The icon follows the text in the highlight
export const menuIconClasses = 'size-4 shrink-0 text-text-muted group-data-highlighted:text-brand'

/** Same look as the BaseField label, in text-muted because it is secondary (§10.3). */
export const menuLabelClasses = 'px-3 pt-2 pb-1 text-xs font-semibold tracking-wider text-text-muted uppercase'
