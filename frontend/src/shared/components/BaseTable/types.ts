export interface TableColumn {
  key: string
  label: string
  align?: 'start' | 'end' | 'center'
  /** Tailwind width class, e.g. 'w-32'. */
  width?: string
  /** Header only for screen readers (e.g. "Ações"). */
  hideLabel?: boolean
}
