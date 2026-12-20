import { describe, expect, it } from 'vitest'

import { cancelReceiptFormSchema, correctReceiptFormSchema, reasonFormSchema } from './purchase-actions.schema'

const first = (result: { success: boolean; error?: { issues: { path: PropertyKey[]; message: string }[] } }, path?: string) =>
  result.success ? null : (result.error!.issues.find((issue) => path === undefined || issue.path[0] === path)?.message ?? null)

describe('purchase actions schema (Purchasing 09 §7)', () => {
  it('refuses a reason of 9 characters after trimming, accepts 10 and refuses 501', () => {
    // case 10
    expect(first(reasonFormSchema.safeParse({ reason: '  123456789  ' }))).toBe('Informe o motivo, com pelo menos 10 caracteres.')
    expect(reasonFormSchema.safeParse({ reason: '1234567890' }).success).toBe(true)
    expect(first(reasonFormSchema.safeParse({ reason: 'a'.repeat(501) }))).toBe('Use no máximo 500 caracteres.')
  })

  it('asks for the password and keeps its spaces', () => {
    // case 11
    expect(first(cancelReceiptFormSchema.safeParse({ reason: 'Entrega recusada', password: '' }), 'password')).toBe('Informe a sua senha.')
    const result = cancelReceiptFormSchema.safeParse({ reason: 'Entrega recusada', password: ' com espaços ' })
    expect(result.success && result.data.password).toBe(' com espaços ')
  })

  it('refuses a zero value or quantity and wants whole numbers in un', () => {
    // case 12
    const base = { withoutSupplier: false, reason: 'Valor digitado errado', password: 'x' }
    const kg = correctReceiptFormSchema({ whole: false, noun: 'kg' })
    const un = correctReceiptFormSchema({ whole: true, noun: 'un' })
    expect(first(kg.safeParse({ ...base, quantity: '0', totalValue: '10' }), 'quantity')).toBe('Informe a quantidade recebida.')
    expect(first(kg.safeParse({ ...base, quantity: '1', totalValue: '0' }), 'totalValue')).toBe('Informe o valor total pago.')
    expect(first(un.safeParse({ ...base, quantity: '1.5', totalValue: '10' }), 'quantity')).toBe('Use um número inteiro de un.')
    expect(kg.safeParse({ ...base, quantity: '1.5', totalValue: '10' }).success).toBe(true)
  })

  it('accepts a correction whose numbers did not change (the button is what stays disabled)', () => {
    // case 13
    const kg = correctReceiptFormSchema({ whole: false, noun: 'kg' })
    expect(kg.safeParse({ quantity: '8', totalValue: '302.40', withoutSupplier: false, reason: 'Valor digitado errado', password: 'x' }).success).toBe(true)
  })
})
