import type { z } from 'zod'

import type {
  emailCheckSchema,
  issuedPasswordSchema,
  memberRoleSchema,
  memberStatusSchema,
  teamMemberSchema,
  teamSummarySchema,
} from './schemas/member.schema'

export type MemberRole = z.infer<typeof memberRoleSchema>
export type MemberStatus = z.infer<typeof memberStatusSchema>
export type TeamMember = z.infer<typeof teamMemberSchema>
export type TeamSummary = z.infer<typeof teamSummarySchema>
export type EmailAvailability = z.infer<typeof emailCheckSchema>['status']
/** A temporary password just issued: lives only while its dialog is open (Team 05 §9.3). */
export type IssuedPassword = z.infer<typeof issuedPasswordSchema>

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
  | { kind: 'reset-password' }

/** Body of POST /team/members (Team 02 §4.2). */
export interface AddMemberPayload {
  email: string
  name: string
  phone: string | null
  role: MemberRole
}
