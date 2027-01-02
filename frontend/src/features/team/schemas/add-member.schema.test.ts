import { describe, expect, it } from 'vitest'

import { addMemberFormSchema, readTeamNotice } from './add-member.schema'
import { emailCheckSchema, issuedPasswordSchema } from './member.schema'

const VALUES = { email: 'fernanda.santos@exemplo.com', name: 'Fernanda Santos', phone: '', role: 'cook' as const }

// Example of Team 02 §4.2
const ISSUED = {
  member: {
    id: '6b1f8c3e-2f4a-4c1b-9d2e-1a2b3c4d5e6f',
    user_id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
    name: 'Fernanda Santos',
    email: 'fernanda.santos@exemplo.com',
    phone: null,
    role: 'cook',
    status: 'pending',
    joined_at: '2026-10-01T12:00:00Z',
    is_owner: false,
  },
  temporary_password: 'K7QM-9XRT-4HWZ',
}

function messages(result: { success: boolean; error?: { issues: { message: string }[] } }): string[] {
  return result.error?.issues.map((issue) => issue.message) ?? []
}

describe('addMemberFormSchema', () => {
  it('accepts a complete form without the phone', () => {
    // case 01
    expect(addMemberFormSchema.safeParse(VALUES).success).toBe(true)
  })

  it('asks for the role', () => {
    // case 02
    const result = addMemberFormSchema.safeParse({ ...VALUES, role: null })

    expect(messages(result)).toEqual(['Escolha o cargo do colaborador.'])
  })

  it('accepts an accented e-mail, as the backend does', () => {
    // case 03
    expect(addMemberFormSchema.safeParse({ ...VALUES, email: 'joão@exemplo.com' }).success).toBe(true)
  })

  it.each([
    ['', 'Informe o e-mail do colaborador.'],
    ['fernanda@', 'Informe um e-mail válido.'],
  ])('refuses the e-mail %j', (email, message) => {
    expect(messages(addMemberFormSchema.safeParse({ ...VALUES, email }))).toEqual([message])
  })

  it('refuses an invalid phone and a short name', () => {
    const result = addMemberFormSchema.safeParse({ ...VALUES, name: 'Fe', phone: '(11) 1234' })

    expect(messages(result)).toEqual(['Informe o nome completo.', 'Telefone inválido. Informe DDD e número.'])
  })
})

describe('issuedPasswordSchema', () => {
  it('accepts the Team 02 example', () => {
    // case 04
    expect(issuedPasswordSchema.parse(ISSUED)).toEqual(ISSUED)
  })

  it('refuses a response without the password, without echoing any value', () => {
    // case 05
    const result = issuedPasswordSchema.safeParse({ ...ISSUED, temporary_password: undefined })

    expect(result.success).toBe(false)
    const issues = JSON.stringify(result.error?.issues)
    expect(issues).not.toContain('Fernanda')
    expect(issues).not.toContain('exemplo.com')
  })

  it('never echoes the password of an invalid response', () => {
    const result = issuedPasswordSchema.safeParse({ ...ISSUED, temporary_password: 'short' })

    expect(result.success).toBe(false)
    expect(JSON.stringify(result.error?.issues)).not.toContain('short')
  })
})

describe('emailCheckSchema', () => {
  it('refuses a status outside the contract', () => {
    // case 06
    expect(emailCheckSchema.safeParse({ status: 'unknown' }).success).toBe(false)
    expect(emailCheckSchema.parse({ status: 'available' })).toEqual({ status: 'available' })
  })
})

describe('readTeamNotice', () => {
  it('reads the notice of the registration', () => {
    expect(readTeamNotice({ teamNotice: 'Cadastro de Fernanda concluído.' })).toBe('Cadastro de Fernanda concluído.')
  })

  it.each([null, undefined, {}, { teamNotice: '' }, { teamNotice: 42 }, { teamNotice: 'x'.repeat(301) }])(
    'ignores %j',
    (state) => {
      expect(readTeamNotice(state)).toBeNull()
    },
  )
})
