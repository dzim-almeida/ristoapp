import type { z } from 'zod'

import type {
  memberRoleSchema,
  memberStatusSchema,
  teamMemberSchema,
  teamSummarySchema,
} from './schemas/member.schema'

export type MemberRole = z.infer<typeof memberRoleSchema>
export type MemberStatus = z.infer<typeof memberStatusSchema>
export type TeamMember = z.infer<typeof teamMemberSchema>
export type TeamSummary = z.infer<typeof teamSummarySchema>

export interface TeamFilters {
  /** '' = no search */
  search: string
  role: MemberRole | null
  status: MemberStatus | null
  page: number
}

export interface PaginationMeta {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

export interface Paginated<T> {
  data: T[]
  meta: PaginationMeta
}

export interface MemberProfileBody {
  name: string
  /** null clears it (Team 03 §4.2). */
  phone: string | null
}

/** Actions of a row of the table (Team 04 §10). */
export type MemberAction =
  | { kind: 'change-role'; role: MemberRole }
  | { kind: 'deactivate' }
  | { kind: 'reactivate' }
  | { kind: 'delete' }
  | { kind: 'edit' }
