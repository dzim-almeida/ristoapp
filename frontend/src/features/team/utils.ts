const JOINED_AT = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

/** "2024-06-15T12:00:00Z" → "15/06/2024", in the browser's time zone. */
export function formatJoinedAt(iso: string): string {
  return JOINED_AT.format(new Date(iso))
}

/** "membro" or "membros" in the range of the table footer ("Exibindo 1 a 6 de 6 membros"). */
export function membersNoun(count: number): string {
  return count === 1 ? 'membro' : 'membros'
}
