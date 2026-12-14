import { describe, expect, it } from 'vitest'

import { describeHistoryEntry, historyBaseUnits } from './history'
import type { HistoryContext, HistoryEntry } from './types'

const SECOS = 'd23fab43-c70f-473b-ac39-629e6694bb38'
const MERCEARIA = '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71'
const NAMES: Record<string, string> = { [SECOS]: 'Secos', [MERCEARIA]: 'Mercearia' }

const CONTEXT: HistoryContext = { baseUnit: 'g', categoryName: (id) => NAMES[id] ?? null, groupName: (id) => NAMES[id] ?? null }

const entry = (overrides: Partial<HistoryEntry>): HistoryEntry => ({
  id: '3682889a-1850-43b0-9bf2-ca753241a88d',
  entity_type: 'item',
  entity_id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
  entity_name: 'Milho em conserva',
  action: 'update',
  changes: null,
  actor_name: 'Rafael Souza',
  created_at: '2026-10-08T17:00:37Z',
  ...overrides,
})

describe('describeHistoryEntry', () => {
  it('titles the registration without details', () => {
    // case 07
    const created = entry({ action: 'create', changes: { name: { from: null, to: 'Milho' } } })
    expect(describeHistoryEntry(created, CONTEXT)).toEqual({ title: 'Insumo cadastrado', details: [] })
  })

  it('writes one line per changed field', () => {
    // case 08; Inventory 10 · case 07: an old valuation rule change keeps its text
    const changes = {
      valuation_method: { from: 'moving_average', to: 'last_purchase' },
      description: { from: null, to: 'Lata de 2 kg' },
      sku: { from: null, to: 'PRD-1' },
      name: { from: 'Milho', to: 'Milho em conserva' },
    }

    expect(describeHistoryEntry(entry({ changes }), CONTEXT)).toEqual({
      title: 'Insumo alterado',
      details: [
        'Nome: Milho → Milho em conserva',
        'SKU: — → PRD-1',
        'Descrição alterada',
        'Regra de valoração: Custo médio → Última compra',
      ],
    })
  })

  it('shows quantities in the base unit of their time', () => {
    // case 09
    const changes = { base_unit: { from: 'g', to: 'un' }, min_stock: { from: '5000.0000', to: '10.0000' } }

    expect(describeHistoryEntry(entry({ changes }), { ...CONTEXT, baseUnit: 'un' }).details).toEqual([
      'Unidade base: g → un',
      'Estoque mínimo: 5.000 g → 10 un',
    ])
  })

  it('writes the correction factor change with 2 places', () => {
    // Inventory 13 · case 21
    const changes = { correction_factor: { from: '1.00', to: '1.15' } }

    expect(describeHistoryEntry(entry({ changes }), CONTEXT).details).toEqual(['Fator de correção alterado de 1,00 para 1,15'])
  })

  it('names the categories it knows', () => {
    // case 10
    const known = { category_id: { from: SECOS, to: MERCEARIA } }
    const unknown = { category_id: { from: SECOS, to: '00000000-0000-4000-8000-000000000000' } }

    expect(describeHistoryEntry(entry({ changes: known }), CONTEXT).details).toEqual(['Categoria: Secos → Mercearia'])
    expect(describeHistoryEntry(entry({ changes: unknown }), CONTEXT).details).toEqual(['Categoria alterada'])
  })

  it('writes the group change, and the category going to or coming from none', () => {
    // Inventory 49 · case 34
    const group = { group_id: { from: SECOS, to: MERCEARIA } }
    const cleared = { category_id: { from: SECOS, to: null } }
    const set = { category_id: { from: null, to: MERCEARIA } }
    const both = { category_id: { from: SECOS, to: MERCEARIA }, group_id: { from: SECOS, to: MERCEARIA } }

    expect(describeHistoryEntry(entry({ changes: group }), CONTEXT).details).toEqual(['Grupo: Secos → Mercearia'])
    expect(describeHistoryEntry(entry({ changes: cleared }), CONTEXT).details).toEqual(['Categoria: Secos → sem categoria'])
    expect(describeHistoryEntry(entry({ changes: set }), CONTEXT).details).toEqual(['Categoria: sem categoria → Mercearia'])
    expect(describeHistoryEntry(entry({ changes: both }), CONTEXT).details).toEqual(['Grupo: Secos → Mercearia', 'Categoria: Secos → Mercearia'])
    expect(describeHistoryEntry(entry({ changes: { group_id: { from: SECOS, to: '00000000-0000-4000-8000-000000000000' } } }), CONTEXT).details).toEqual(['Grupo alterado'])
  })

  it('describes a new package factor', () => {
    // case 11
    const changes = { factor: { from: '1200.0000', to: '1250.0000' } }

    expect(describeHistoryEntry(entry({ entity_type: 'package', entity_name: 'Lata', changes }), CONTEXT)).toEqual({
      title: 'Embalagem Lata alterada',
      details: ['Fator: 1.200 g → 1.250 g'],
    })
  })

  it('titles a deleted package', () => {
    // case 12
    const changes = { name: { from: 'Caixa', to: null }, factor: { from: '14400.0000', to: null } }
    const deleted = entry({ entity_type: 'package', entity_name: 'Caixa', action: 'delete', changes })

    expect(describeHistoryEntry(deleted, CONTEXT)).toEqual({ title: 'Embalagem Caixa excluída', details: [] })
  })

  it('writes the resale flag change as Sim and Não', () => {
    // Inventory 25 · case 05
    const marked = entry({ changes: { is_resale: { from: false, to: true } } })
    const unmarked = entry({ changes: { is_resale: { from: true, to: false } } })

    expect(describeHistoryEntry(marked, CONTEXT).details).toEqual(['Item de revenda: Não → Sim'])
    expect(describeHistoryEntry(unmarked, CONTEXT).details).toEqual(['Item de revenda: Sim → Não'])
  })

  it('names a field it does not know', () => {
    // case 13
    const changes = { shelf: { from: 'A', to: 'B' } }
    expect(describeHistoryEntry(entry({ changes }), CONTEXT).details).toEqual(['shelf alterado'])
  })

  it('gives older entries the base unit they had before a base change', () => {
    // Found in the end-to-end check: "Contém 5.000 un" for a package created in grams
    const change = entry({
      id: '00000000-0000-4000-8000-000000000003',
      changes: { base_unit: { from: 'g', to: 'un' } },
      created_at: '2026-10-08T17:37:00Z',
    })
    const sameTransaction = entry({ id: '00000000-0000-4000-8000-000000000002', entity_type: 'package', action: 'create', created_at: '2026-10-08T17:37:00Z' })
    const older = entry({ id: '00000000-0000-4000-8000-000000000001', entity_type: 'package', action: 'create', created_at: '2026-10-08T17:36:00Z' })

    const bases = historyBaseUnits([sameTransaction, change, older], 'un')

    expect(bases.get(sameTransaction.id)).toBe('un')
    expect(bases.get(change.id)).toBe('un')
    expect(bases.get(older.id)).toBe('g')
  })
})
