import { describe, expect, it } from 'vitest'

import type { SupplierFormValues, VendorFormRow } from '../types'
import { toCreatePayload } from '../utils'
import { supplierFormSchema, vendorRowErrors } from './supplier-form.schema'

const ROW: VendorFormRow = { key: 'k1', id: null, name: 'Mariana Souza', phone: '(11) 91234-5678', is_primary: true }
const VALID: SupplierFormValues = { name: 'Distribuidora Alvorada', description: '', vendors: [] }

function messages(values: Partial<SupplierFormValues>, path: string): string[] {
  const result = supplierFormSchema.safeParse({ ...VALID, ...values })
  return result.success ? [] : result.error.issues.filter((issue) => issue.path.join('.') === path).map((issue) => issue.message)
}

describe('supplier form schema (Purchasing 02 §7)', () => {
  it('asks for the name and keeps it between 2 and 120 characters, trimming the ends', () => {
    // case 1
    expect(messages({ name: '' }, 'name')[0]).toBe('Informe o nome do fornecedor.')
    expect(messages({ name: 'A' }, 'name')[0]).toBe('O nome deve ter de 2 a 120 caracteres.')
    expect(messages({ name: 'A'.repeat(121) }, 'name')[0]).toBe('O nome deve ter de 2 a 120 caracteres.')
    expect(messages({ name: '  Ab  ' }, 'name')).toEqual([])
  })

  it('accepts an empty description and refuses 501 characters', () => {
    // case 2
    expect(messages({ description: '' }, 'description')).toEqual([])
    expect(messages({ description: 'x'.repeat(501) }, 'description')[0]).toBe('A descrição pode ter no máximo 500 caracteres.')
  })

  it('validates the vendor name and the phone', () => {
    // case 3
    expect(messages({ vendors: [{ ...ROW, name: '' }] }, 'vendors.0.name')[0]).toBe('Informe o nome do vendedor.')
    expect(messages({ vendors: [{ ...ROW, phone: '(11) 1234' }] }, 'vendors.0.phone')[0]).toBe(
      'Telefone inválido. Informe DDD e número.',
    )
    expect(messages({ vendors: [{ ...ROW, phone: '(11) 91234-5678' }] }, 'vendors.0.phone')).toEqual([])
    expect(messages({ vendors: [{ ...ROW, phone: '(85) 3412-5678' }] }, 'vendors.0.phone')).toEqual([])
  })

  it('refuses more than 10 vendors', () => {
    // case 4
    const rows = Array.from({ length: 11 }, (_, index) => ({ ...ROW, key: `k${index}`, is_primary: index === 0 }))

    expect(messages({ vendors: rows }, 'vendors')[0]).toBe('Cada fornecedor pode ter até 10 vendedores.')
  })

  it('returns the first message of each field of each line', () => {
    // case 5
    const errors = vendorRowErrors([ROW, { ...ROW, key: 'k2', name: '', phone: '123' }])

    expect(errors).toEqual([{}, { name: 'Informe o nome do vendedor.', phone: 'Telefone inválido. Informe DDD e número.' }])
  })

  it('builds the payload with digits only, no empty description and a trimmed name', () => {
    // case 6
    const payload = toCreatePayload({ name: '  Alvorada ', description: '   ', vendors: [{ ...ROW, name: ' Mariana ' }] })

    expect(payload).toEqual({ name: 'Alvorada', vendors: [{ name: 'Mariana', phone: '11912345678', is_primary: true }] })
    expect(toCreatePayload({ ...VALID, description: ' Entrega às terças ' }).description).toBe('Entrega às terças')
  })
})
