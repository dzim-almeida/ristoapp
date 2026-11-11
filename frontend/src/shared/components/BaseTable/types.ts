export interface TableColumn {
  key: string
  label: string
  align?: 'start' | 'end' | 'center'
  /** Tailwind width class, e.g. 'w-32'. */
  width?: string
  /** Header only for screen readers (e.g. "Ações"). */
  hideLabel?: boolean
  /** Stays visible while the table scrolls sideways. Without any sticky column, the first one is used. */
  sticky?: boolean
  /** Extra classes for the header and the cells of this column, e.g. 'hidden sm:table-cell' to drop it on phones. */
  class?: string
}
