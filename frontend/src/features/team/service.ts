import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { TEAM_PAGE_SIZE } from './constants'
import { emailCheckSchema, issuedPasswordSchema, teamMemberSchema, teamSummarySchema } from './schemas/member.schema'
import type {
  AddMemberPayload,
  EmailAvailability,
  IssuedPassword,
  MemberProfileBody,
  MemberRole,
  Paginated,
  TeamFilters,
  TeamMember,
  TeamSummary,
} from './types'

// The team routes renew an expired access token like any protected route: no
// skipAuthRefresh here (Team 04 §8.1)
const memberEnvelope = successEnvelope(teamMemberSchema)
const listEnvelope = paginatedEnvelope(teamMemberSchema)
const summaryEnvelope = successEnvelope(teamSummarySchema)
const emailCheckEnvelope = successEnvelope(emailCheckSchema)
// The validated object goes straight to the composable, then to the dialog (Team 05 §9.3)
const issuedEnvelope = successEnvelope(issuedPasswordSchema)

/** Only the filled filters go to the API. */
function toListParams(filters: TeamFilters): Record<string, string | number> {
  const params: Record<string, string | number> = { page: filters.page, page_size: TEAM_PAGE_SIZE }
  const search = filters.search.trim()
  if (search) params.search = search
  if (filters.role) params.role = filters.role
  if (filters.status) params.status = filters.status
  return params
}

// The id is a validated UUID; encoded anyway, by habit
const memberUrl = (memberId: string) => `/team/members/${encodeURIComponent(memberId)}`

export const teamService = {
  async listMembers(filters: TeamFilters): Promise<Paginated<TeamMember>> {
    const { data } = await http.get<unknown>('/team/members', { params: toListParams(filters) })
    const parsed = listEnvelope.parse(data)
    return { data: parsed.data, meta: parsed.meta }
  },

  async getSummary(): Promise<TeamSummary> {
    const { data } = await http.get<unknown>('/team/members/summary')
    return summaryEnvelope.parse(data).data
  },

  async changeRole(memberId: string, role: MemberRole): Promise<TeamMember> {
    const { data } = await http.patch<unknown>(`${memberUrl(memberId)}/role`, { role })
    return memberEnvelope.parse(data).data
  },

  async changeStatus(memberId: string, isActive: boolean): Promise<TeamMember> {
    const { data } = await http.patch<unknown>(`${memberUrl(memberId)}/status`, { is_active: isActive })
    return memberEnvelope.parse(data).data
  },

  async updateProfile(memberId: string, body: MemberProfileBody): Promise<TeamMember> {
    const { data } = await http.patch<unknown>(memberUrl(memberId), body)
    return memberEnvelope.parse(data).data
  },

  /** The e-mail goes in the body, never in the URL (team agreement, decision 7). */
  async checkEmail(email: string, options: { signal?: AbortSignal } = {}): Promise<EmailAvailability> {
    const { data } = await http.post<unknown>('/team/members/check-email', { email }, { signal: options.signal })
    return emailCheckEnvelope.parse(data).data.status
  },

  async createMember(payload: AddMemberPayload): Promise<IssuedPassword> {
    const { data } = await http.post<unknown>('/team/members', payload)
    return issuedEnvelope.parse(data).data
  },

  async resetPassword(memberId: string): Promise<IssuedPassword> {
    const { data } = await http.post<unknown>(`${memberUrl(memberId)}/temporary-password`)
    return issuedEnvelope.parse(data).data
  },

  async deleteMember(memberId: string): Promise<void> {
    // 204 without body: nothing to validate
    await http.delete(memberUrl(memberId))
  },
}
