import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import type { Supplier, SupplierItemRef } from '../types'
import { buildUpdatePayload } from '../utils'
import { useSupplierEditForm } from './useSupplierEditForm'

const SUPPLIER: Supplier = {
  id: '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Alvorada',
  description: null,
  is_active: true,
  vendors: [],
  item_count: 4,
  created_at: '2026-09-03T10:00:00.000Z',
  updated_at: '2026-12-15T14:03:11.204Z',
}

const ITEM: SupplierItemRef = {
  id: '3c2a0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Leite',
  sku: null,
  category_name: 'Laticínios',
  unit: 'l',
  base_unit: 'ml',
  is_active: true,
}

function setup(onSubmit = vi.fn()) {
  let api!: ReturnType<typeof useSupplierEditForm>
  mount(
    defineComponent({
      setup() {
        api = useSupplierEditForm(SUPPLIER, onSubmit)
        return () => null
      },
    }),
  )
  return { api, onSubmit }
}

describe('useSupplierEditForm with the item operations (Purchasing 04 §8.6)', () => {
  it('counts the operations in changeCount and isDirty, and discard and reseed clear them', () => {
    // case 45
    const { api } = setup()
    expect(api.isDirty.value).toBe(false)

    api.pending.linkItem(ITEM, null)
    api.pending.unlink('other', 1)
    expect(api.changeCount.value).toBe(2)
    expect(api.isDirty.value).toBe(true)

    api.discard()
    expect(api.changeCount.value).toBe(0)

    api.pending.linkItem(ITEM, '10.0000')
    api.reseed({ ...SUPPLIER, updated_at: '2026-12-18T10:00:00.000Z' })
    expect(api.pending.operations.value).toBe(0)
  })

  it('hands the submit the items block only with operations, plus the token in the payload', async () => {
    // case 46
    const { api, onSubmit } = setup()
    api.pending.linkItem(ITEM, '10.0000')
    api.form.setFieldValue('name', 'Alvorada Nova')

    await api.form.handleSubmit()

    const submission = onSubmit.mock.calls[0]![0]
    expect(submission.items).toEqual({ link: [{ item_id: ITEM.id, price: '10.0000' }], set_price: [], unlink: [] })
    expect(submission.index.link).toEqual([ITEM.id])
    expect(buildUpdatePayload(submission.baseline, submission.values, SUPPLIER.updated_at, submission.items)).toEqual({
      expected_updated_at: SUPPLIER.updated_at,
      name: 'Alvorada Nova',
      items: submission.items,
    })

    api.pending.clear()
    await api.form.handleSubmit()
    expect(onSubmit.mock.calls[1]![0].items).toBeUndefined()
  })
})
