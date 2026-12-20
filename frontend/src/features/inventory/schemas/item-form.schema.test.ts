import { describe, expect, it } from 'vitest'

import type { ItemFormValues } from '../types'
import { basePreview, normalizeName } from '../utils'
import { itemFormDefaults, itemFormSchema, supplierPriceMessage, toCreateItemPayload, toSuppliersPayload } from './item-form.schema'

const CATEGORY_ID = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e'
const GROUP_ID = '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b'

/** The example of Inventory 02 §4.2. */
function milho(overrides: Partial<ItemFormValues> = {}): ItemFormValues {
  return {
    ...itemFormDefaults(),
    name: 'Milho em conserva',
    sku: 'PRD-00124',
    description: 'Peso drenado. Marca preferida: Exemplo.',
    groupId: GROUP_ID,
    categoryId: CATEGORY_ID,
    unit: 'kg',
    minStock: '5.000',
    maxStock: '30.000',
    packages: [
      { name: 'Lata', factorQuantity: '1.200', factorUnit: 'kg' },
      { name: 'Caixa', factorQuantity: '14.400', factorUnit: 'kg' },
    ],
    initialQuantity: '10.000',
    initialUnit: { kind: 'package', index: 0 },
    costMode: 'total',
    initialCost: '129.00',
    ...overrides,
  }
}

/** Messages by field path of a failed validation. */
function errors(values: ItemFormValues): Record<string, string> {
  const result = itemFormSchema.safeParse(values)
  const map: Record<string, string> = {}
  for (const issue of result.error?.issues ?? []) {
    const path = issue.path
      .map((part, index) => (typeof part === 'number' ? `[${part}]` : index ? `.${String(part)}` : String(part)))
      .join('')
    map[path] ??= issue.message
  }
  return map
}

describe('item form schema', () => {
  it('accepts the example and builds the API body', () => {
    // case 01; Inventory 10 · case 02: no valuation_method in the body
    expect(errors(milho())).toEqual({})
    expect(toCreateItemPayload(milho())).toEqual({
      name: 'Milho em conserva',
      sku: 'PRD-00124',
      group_id: GROUP_ID,
      category_id: CATEGORY_ID,
      description: 'Peso drenado. Marca preferida: Exemplo.',
      unit: 'kg',
      min_stock: '5.000',
      max_stock: '30.000',
      packages: [
        { name: 'Lata', factor: { quantity: '1.200', unit: 'kg' } },
        { name: 'Caixa', factor: { quantity: '14.400', unit: 'kg' } },
      ],
      initial_stock: { quantity: '10.000', package_index: 0 },
      initial_cost: { total_value: '129.00' },
      correction_factor: '1.00',
      is_resale: false,
    })
  })

  it('validates the correction factor between 1,00 and 99,99 with 2 places', () => {
    // Inventory 13 · case 05
    expect(itemFormDefaults().correctionFactor).toBe('1.00')
    expect(errors(milho({ correctionFactor: '0.99' })).correctionFactor).toBe('O fator de correção não pode ser menor que 1,00.')
    expect(errors(milho({ correctionFactor: '100.00' })).correctionFactor).toBe('O fator de correção pode ser no máximo 99,99.')
    expect(errors(milho({ correctionFactor: '1.155' })).correctionFactor).toBe('Use no máximo 2 casas decimais.')
    expect(errors(milho({ correctionFactor: null })).correctionFactor).toBe('Informe o fator de correção.')
    expect(errors(milho({ correctionFactor: '1.15' }))).toEqual({})
    expect(toCreateItemPayload(milho({ correctionFactor: '1.15' })).correction_factor).toBe('1.15')
  })

  it('validates name, SKU and description', () => {
    // case 02
    expect(errors(milho({ name: 'M' })).name).toBe('Informe o nome do insumo.')
    expect(errors(milho({ name: 'x'.repeat(121) })).name).toBe('O nome pode ter no máximo 120 caracteres.')
    expect(errors(milho({ sku: 'PRD#1' })).sku).toBe('Use letras, números, espaço e . _ / -.')
    expect(errors(milho({ description: 'x'.repeat(1001) })).description).toBe('A descrição pode ter no máximo 1000 caracteres.')
  })

  it('requires the group and the unit, but not the category', () => {
    // case 03; Inventory 49 · case 09
    const result = errors(milho({ groupId: null, categoryId: null, unit: null }))
    expect(result.groupId).toBe('Escolha o grupo.')
    expect(result.categoryId).toBeUndefined()
    expect(result.unit).toBe('Escolha a unidade de medida.')
    expect(errors(milho({ categoryId: null }))).toEqual({})
    expect(toCreateItemPayload(milho({ categoryId: null })).category_id).toBeNull()
  })

  it('requires the initial stock and its cost when above zero', () => {
    // case 04
    expect(errors(milho({ initialQuantity: null })).initialQuantity).toBe('Informe o estoque inicial. Use 0 se não houver.')
    expect(errors(milho({ initialQuantity: '0.000', initialCost: null }))).toEqual({})
    expect(errors(milho({ initialQuantity: '10.000', initialCost: null })).initialCost).toBe('Informe o custo do estoque inicial.')
  })

  it('checks the cost bounds', () => {
    // case 05
    expect(errors(milho({ initialCost: '0.00' })).initialCost).toBe('O custo precisa ser maior que zero.')
    expect(errors(milho({ initialCost: '100000000.00' })).initialCost).toBe('O valor total pode ser no máximo R$ 99.999.999,99.')
    expect(errors(milho({ costMode: 'unit_price', initialCost: '12.9000' }))).toEqual({})
  })

  it('needs the maximum above the minimum', () => {
    // case 06
    const message = 'O máximo precisa ser maior que o mínimo.'
    expect(errors(milho({ minStock: '30.000', maxStock: '5.000' })).maxStock).toBe(message)
    expect(errors(milho({ minStock: '30.000', maxStock: '30.000' })).maxStock).toBe(message)
  })

  it('refuses a repeated package name, ignoring case and accents', () => {
    // case 07
    const message = 'Já existe uma embalagem com este nome.'
    const lata = { name: 'Lata', factorQuantity: '1.200', factorUnit: 'kg' } as const
    expect(errors(milho({ packages: [lata, { ...lata, name: 'LATA' }] }))['packages[1].name']).toBe(message)
    expect(errors(milho({ packages: [lata, { ...lata, name: 'Láta' }] }))['packages[1].name']).toBe(message)
  })

  it('checks factor and unit of each package', () => {
    // case 08
    const result = errors(
      milho({
        initialUnit: { kind: 'unit', unit: 'kg' },
        packages: [
          { name: 'A', factorQuantity: null, factorUnit: 'kg' },
          { name: 'B', factorQuantity: '0.000', factorUnit: 'kg' },
          { name: 'C', factorQuantity: '1.000', factorUnit: 'un' },
        ],
      }),
    )
    expect(result['packages[0].factorQuantity']).toBe('Informe quanto a embalagem contém.')
    expect(result['packages[1].factorQuantity']).toBe('Informe quanto a embalagem contém.')
    expect(result['packages[2].factorUnit']).toBe('Escolha uma unidade compatível com a unidade de medida.')
  })

  it('allows up to 20 packages', () => {
    // case 09
    const packages = Array.from({ length: 21 }, (_, index) => ({
      name: `Pacote ${index}`,
      factorQuantity: '1.000',
      factorUnit: 'kg' as const,
    }))
    expect(errors(milho({ packages, initialUnit: { kind: 'unit', unit: 'kg' } })).packages).toBe('Cadastre no máximo 20 embalagens.')
  })

  it('builds the body of a simple item', () => {
    // case 10
    const payload = toCreateItemPayload(
      milho({ sku: '  ', description: '', initialQuantity: '0.000', initialCost: null, initialUnit: { kind: 'unit', unit: 'kg' }, packages: [] }),
    )
    expect(payload.sku).toBeNull()
    expect(payload.description).toBeNull()
    expect(payload.initial_cost).toBeUndefined()
    expect(payload.initial_stock).toEqual({ quantity: '0.000', unit: 'kg' })
  })

  it('sends is_resale, false by default', () => {
    // Inventory 25 · case 02
    expect(itemFormDefaults().isResale).toBe(false)
    expect(toCreateItemPayload(milho()).is_resale).toBe(false)
    expect(toCreateItemPayload(milho({ isResale: true })).is_resale).toBe(true)
  })
})

describe('item utils', () => {
  it('normalizes names as the backend', () => {
    // case 11
    expect(normalizeName('  Muçarela  Búfala ')).toBe('mucarela bufala')
  })

  it('previews quantities in the base unit', () => {
    // case 12
    expect(basePreview('10', '1200', 'g')).toBe('12.000 g')
    expect(basePreview('1.5', '1000', 'ml')).toBe('1.500 ml')
  })
})

describe('suppliers of the registration (Inventory 58)', () => {
  const rows = [
    { supplierId: '6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a0b', name: 'Hortifrúti São José', vendorName: null, price: '24.5000' },
    { supplierId: '7a2d1c63-2d3e-4f40-9b5c-6d7e8f9a0b1c', name: 'Laticínios Boa Vista', vendorName: null, price: null },
  ]

  it('1: an empty list leaves the key out', () => {
    expect(toSuppliersPayload([])).toBeUndefined()
  })

  it('2: sends each supplier with its price or null', () => {
    expect(toSuppliersPayload(rows)).toEqual([
      { supplier_id: rows[0]!.supplierId, price: '24.5000' },
      { supplier_id: rows[1]!.supplierId, price: null },
    ])
  })

  it('3: names the price the API would refuse', () => {
    expect(supplierPriceMessage(null)).toBeNull()
    expect(supplierPriceMessage('0')).toBe('Informe um preço maior que zero.')
    expect(supplierPriceMessage('100000')).toBe('O preço pode ir até R$ 99.999,9999.')
    expect(supplierPriceMessage('24.5')).toBeNull()
  })

  it('4: the body of the form alone has no suppliers key', () => {
    expect(toCreateItemPayload({ ...itemFormDefaults(), name: 'Milho', unit: 'kg' })).not.toHaveProperty('suppliers')
  })
})
