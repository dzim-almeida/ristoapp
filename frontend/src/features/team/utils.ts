import type { TeamMember } from './types'

const JOINED_AT = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

/** "2024-06-15T12:00:00Z" → "15/06/2024", in the browser's time zone. */
export function formatJoinedAt(iso: string): string {
  return JOINED_AT.format(new Date(iso))
}

/** "membro" or "membros" in the range of the table footer ("Exibindo 1 a 6 de 6 membros"). */
export function membersNoun(count: number): string {
  return count === 1 ? 'membro' : 'membros'
}

/** Why the row has no actions menu; null when it has one (Team 06 §5, same order). */
export function memberLockReason(member: TeamMember, currentUser: { id: string | null; isOwner: boolean }): string | null {
  if (member.user_id === currentUser.id) return 'Seu próprio acesso não pode ser alterado aqui'
  if (member.is_owner) return 'Só o próprio dono pode alterar a conta dele'
  // Any status: reactivating an inactive admin is an action on an admin too
  if (member.role === 'admin' && !currentUser.isOwner) return 'Só o dono do restaurante pode alterar outro administrador'
  return null
}
