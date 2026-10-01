import { http } from '@/shared/api/client'
import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { TEAM_PAGE_SIZE } from './constants'
import { teamMemberSchema, teamSummarySchema } from './schemas/member.schema'
import type { MemberProfileBody, MemberRole, Paginated, TeamFilters, TeamMember, TeamSummary } from './types'

// The team routes renew an expired access token like any protected route: no
// skipAuthRefresh here (Team 04 §8.1)
const memberEnvelope = successEnvelope(teamMemberSchema)
const listEnvelope = paginatedEnvelope(teamMemberSchema)
const summaryEnvelope = successEnvelope(teamSummarySchema)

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

  async deleteMember(memberId: string): Promise<void> {
    // 204 without body: nothing to validate
    await http.delete(memberUrl(memberId))
  },
}
