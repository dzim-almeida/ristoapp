/** A person to choose on a shared device (UI 12). The order is the caller's: never reordered. */
export interface OperatorOption {
  id: string
  name: string
  /** Cannot be chosen now (a blocked PIN); `hint` says why ("bloqueado, 4:32"). */
  disabled?: boolean
  hint?: string
}

/** Accent- and case-insensitive text for the local search. */
export function searchable(text: string): string {
  return text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLocaleLowerCase('pt-BR').trim()
}
