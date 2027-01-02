import { describe, expect, expectTypeOf, it } from 'vitest'

import type { Role } from '@/features/auth/types'
import { formatPhone } from '@/shared/utils/phone'

import { formatJoinedAt } from '../utils'
import { readTeamQuery } from './filters.schema'
import { memberRoleSchema, teamMemberSchema } from './member.schema'
import { memberProfileFormSchema } from './profile.schema'

// Example of Team 01 §4.1
const MEMBER = {
  id: '6b1f8c3e-2f4a-4c1b-9d2e-1a2b3c4d5e6f',
  user_id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  name: 'Beatriz Helena Lima',
  email: 'beatriz.lima@ristoapp.com',
  phone: '11987654321',
  role: 'admin',
  status: 'active',
  joined_at: '2024-06-15T12:00:00Z',
  is_owner: false,
}

describe('teamMemberSchema', () => {
  it('accepts the Team 01 example', () => {
    // case 01
    expect(teamMemberSchema.parse(MEMBER)).toEqual(MEMBER)
  })

  it.each([
    [null, true],
    ['119876', false],
  ])('phone %j is accepted: %s', (phone, ok) => {
    // case 02
    expect(teamMemberSchema.safeParse({ ...MEMBER, phone }).success).toBe(ok)
  })

  it('refuses an unknown status', () => {
    // case 03
    expect(teamMemberSchema.safeParse({ ...MEMBER, status: 'deleted' }).success).toBe(false)
  })

  it('accepts is_owner and reads a member without it as false', () => {
    // Team 07, case 03
    const { is_owner: _omitted, ...old } = MEMBER

    expect(teamMemberSchema.parse({ ...MEMBER, is_owner: true }).is_owner).toBe(true)
    expect(teamMemberSchema.parse(old).is_owner).toBe(false)
  })

  it('has the same roles as the auth feature', () => {
    // case 04
    expectTypeOf<(typeof memberRoleSchema)['options'][number]>().toEqualTypeOf<Role>()
    expect([...memberRoleSchema.options].sort()).toEqual(['admin', 'cook', 'stockist'])
  })
})

describe('readTeamQuery', () => {
  it('drops an invalid role and keeps the search', () => {
    // case 05
    expect(readTeamQuery({ cargo: 'chef', busca: 'ana' })).toEqual({ search: 'ana', role: null, status: null, page: 1 })
  })

  it.each(['-3', 'abc'])('falls back to page 1 for %j', (pagina) => {
    // case 06
    expect(readTeamQuery({ pagina }).page).toBe(1)
  })

  it('cuts the search at 100 characters', () => {
    // case 07
    expect(readTeamQuery({ busca: 'a'.repeat(150) }).search).toHaveLength(100)
  })

  it('takes the first value of a repeated parameter', () => {
    // case 08
    expect(readTeamQuery({ cargo: ['admin', 'cook'] }).role).toBe('admin')
  })
})

describe('memberProfileFormSchema', () => {
  it('accepts an empty phone', () => {
    // case 09
    expect(memberProfileFormSchema.safeParse({ name: 'Fernanda Santos', phone: '' }).success).toBe(true)
  })

  it('asks for the full name', () => {
    // case 10
    const result = memberProfileFormSchema.safeParse({ name: 'Fe', phone: '' })

    expect(result.success ? [] : result.error.issues.map((issue) => issue.message)).toEqual(['Informe o nome completo.'])
  })
})

describe('formatting', () => {
  it.each([
    ['11987654321', '(11) 98765-4321'],
    ['1134125678', '(11) 3412-5678'],
    ['123', '123'],
  ])('formats the phone %s', (digits, expected) => {
    // case 11
    expect(formatPhone(digits)).toBe(expected)
  })

  it('formats the joining date in pt-BR', () => {
    // case 12
    expect(formatJoinedAt('2024-06-15T12:00:00Z')).toBe('15/06/2024')
  })
})
