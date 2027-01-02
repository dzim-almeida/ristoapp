import { describe, expect, it } from 'vitest'

import type { TeamMember } from './types'
import { memberLockReason } from './utils'

const ME = '11111111-1111-4111-8111-111111111111'

const OWN_ACCESS = 'Seu próprio acesso não pode ser alterado aqui'
const OWNER_ROW = 'Só o próprio dono pode alterar a conta dele'
const OTHER_ADMIN = 'Só o dono do restaurante pode alterar outro administrador'

function member(overrides: Partial<TeamMember>): TeamMember {
  return {
    id: '6b1f8c3e-2f4a-4c1b-9d2e-1a2b3c4d5e6f',
    user_id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
    name: 'Marcos Silva',
    email: 'marcos.silva@ristoapp.com',
    phone: null,
    role: 'stockist',
    status: 'active',
    joined_at: '2024-08-20T12:00:00Z',
    is_owner: false,
    ...overrides,
  }
}

const admin = { id: ME, isOwner: false }
const owner = { id: ME, isOwner: true }

describe('memberLockReason', () => {
  it('locks the own row', () => {
    // Team 07, case 04
    expect(memberLockReason(member({ user_id: ME, role: 'admin' }), admin)).toBe(OWN_ACCESS)
  })

  it('locks the owner', () => {
    // Team 07, case 05
    expect(memberLockReason(member({ role: 'admin', is_owner: true }), admin)).toBe(OWNER_ROW)
  })

  it.each(['active', 'pending', 'inactive'] as const)('locks another %s admin for who is not the owner', (status) => {
    // Team 07, case 06
    expect(memberLockReason(member({ role: 'admin', status }), admin)).toBe(OTHER_ADMIN)
  })

  it.each(['stockist', 'cook'] as const)('keeps the menu of a %s', (role) => {
    // Team 07, case 07
    expect(memberLockReason(member({ role }), admin)).toBeNull()
    expect(memberLockReason(member({ role }), owner)).toBeNull()
  })

  it('keeps the menu of another admin for the owner', () => {
    // Team 07, case 07
    expect(memberLockReason(member({ role: 'admin' }), owner)).toBeNull()
  })

  it("shows the own access text on the owner's own row", () => {
    // Team 07, case 08: the own row comes before the owner rule (Team 06 §5)
    expect(memberLockReason(member({ user_id: ME, role: 'admin', is_owner: true }), owner)).toBe(OWN_ACCESS)
  })
})
