import { describe, expect, it } from 'vitest'

import { registerFormSchema, type RegisterFormValues } from './register.schema'

const valid: RegisterFormValues = {
  name: 'Carlos André Silveira',
  email: 'helena@seurestaurante.com',
  phone: '(11) 98765-4321',
  password: 'uma-senha-longa',
  cnpj: '12.ABC.345/01DE-35',
  corporateName: 'Bistrô e Trattoria Bella Ltda.',
  tradeName: 'Bistrô & Trattoria Bella',
  acceptTerms: true,
}

function errorsOf(values: Partial<RegisterFormValues>): string[] {
  const result = registerFormSchema.safeParse({ ...valid, ...values })
  return result.success ? [] : result.error.issues.map((issue) => issue.message)
}

describe('registerFormSchema', () => {
  it('accepts valid values', () => {
    // case 10
    expect(errorsOf({})).toEqual([])
  })

  it.each([
    ['case 12: accented e-mail', { email: 'joão@restaurante.com.br' }],
    ['case 14: masked mobile phone', { phone: '(11) 98765-4321' }],
    ['landline phone', { phone: '(85) 3412-5678' }],
    ['case 18: masked alphanumeric CNPJ', { cnpj: '12.ABC.345/01DE-35' }],
    ['numeric CNPJ without mask', { cnpj: '11222333000181' }],
    ['password with spaces around', { password: '  frase com espaços  ' }],
    ['Auth 22 case 2: empty trade name', { tradeName: '' }],
    ['trade name of only spaces', { tradeName: '   ' }],
  ])('accepts %s', (_name, values) => {
    expect(errorsOf(values)).toEqual([])
  })

  it.each([
    ['case 11: 2-character name', { name: 'Ca' }, 'Informe seu nome completo.'],
    ['name over 150', { name: 'x'.repeat(151) }, 'O nome pode ter no máximo 150 caracteres.'],
    ['empty e-mail', { email: '' }, 'Informe seu e-mail.'],
    ['case 13: incomplete e-mail', { email: 'carlos@' }, 'Informe um e-mail válido.'],
    ['empty phone', { phone: '' }, 'Informe o telefone do responsável.'],
    ['case 15: phone without area code', { phone: '98765-4321' }, 'Telefone inválido. Informe DDD e número.'],
    ['case 16: 7-character password', { password: 'x'.repeat(7) }, 'A senha precisa ter pelo menos 8 caracteres.'],
    ['password over 128', { password: 'x'.repeat(129) }, 'A senha pode ter no máximo 128 caracteres.'],
    ['case 17: only spaces', { password: ' '.repeat(8) }, 'A senha não pode ser composta só de espaços.'],
    ['Auth 22 case 1: empty corporate name', { corporateName: '' }, 'Informe a razão social.'],
    ['Auth 22 case 1: corporate name over 200', { corporateName: 'x'.repeat(201) }, 'A razão social pode ter no máximo 200 caracteres.'],
    ['Auth 22 case 2: 1-character trade name', { tradeName: 'B' }, 'O nome fantasia precisa ter pelo menos 2 caracteres.'],
    ['trade name over 150', { tradeName: 'x'.repeat(151) }, 'O nome fantasia pode ter no máximo 150 caracteres.'],
    ['empty CNPJ', { cnpj: '' }, 'Informe o CNPJ.'],
    ['case 19: wrong check digit', { cnpj: '11.222.333/0001-82' }, 'CNPJ inválido.'],
    ['case 20: terms not accepted', { acceptTerms: false }, 'Para continuar, aceite os Termos de uso e a Política de privacidade.'],
  ])('rejects %s', (_name, values, message) => {
    expect(errorsOf(values)).toEqual([message])
  })
})
