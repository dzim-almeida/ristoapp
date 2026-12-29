import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseIconButton, BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { BOX_12 } from '../test-support/fixtures'
import type { BaseUnit, ItemPackage } from '../types'
import MeasurementRow from './MeasurementRow.vue'

const mountRow = (baseUnit: BaseUnit, packages: ItemPackage[] = [], removable = true) =>
  mount({
    render: () =>
      h(BaseTooltipProvider, () =>
        h(MeasurementRow, { row: { quantity: '3', unit: null, packageId: null }, baseUnit, packages, itemName: 'Cerveja', removable }),
      ),
  })
const labels = (wrapper: ReturnType<typeof mountRow>) => wrapper.getComponent(BaseSelect).props('options').map((option: { label: string }) => option.label)

describe('MeasurementRow', () => {
  it('offers the units of the base of the item', () => {
    // Stock-Count 10 · case 14
    expect(labels(mountRow('g'))).toEqual(['kg', 'g'])
    expect(labels(mountRow('ml'))).toEqual(['L', 'ml'])
    expect(labels(mountRow('un'))).toEqual(['un'])
  })

  it('offers the packages the API sent as active, and hands a package back', () => {
    // Stock-Count 10 · case 15 (an inactive package never comes from the API)
    const wrapper = mountRow('un', [BOX_12])
    expect(labels(wrapper)).toEqual(['un', 'Caixa com 12 un'])

    wrapper.getComponent(BaseSelect).vm.$emit('update:modelValue', `package:${BOX_12.id}`)
    expect(wrapper.getComponent(MeasurementRow).emitted('update')?.at(-1)).toEqual([{ quantity: '3', unit: null, packageId: BOX_12.id }])
    wrapper.getComponent(BaseSelect).vm.$emit('update:modelValue', 'unit:un')
    expect(wrapper.getComponent(MeasurementRow).emitted('update')?.at(-1)).toEqual([{ quantity: '3', unit: 'un', packageId: null }])
  })

  it('cannot remove the only row', () => {
    // Stock-Count 10 · case 16
    expect(mountRow('un', [], false).getComponent(BaseIconButton).props('disabled')).toBe(true)
    expect(mountRow('un', [], true).getComponent(BaseIconButton).props('disabled')).toBe(false)
  })

  it('lets the quantity field keep its width: the unit and the trash go under it when the row is too narrow', () => {
    // Responsive review 2026-12-14: at 390 px the field had 96 px and its placeholder was cut ("Quantid...")
    const wrapper = mountRow('g')

    const row = wrapper.get('[data-part="measurement-row"]')
    expect(row.classes()).toContain('flex-wrap')
    const quantity = row.get('input')
    expect(quantity.element.closest('div')!.className).toContain('min-w-28')
    // The unit and the trash button travel together, in a group that wraps as one
    const group = row.get('.min-w-40')
    expect(group.findComponent(BaseSelect).exists()).toBe(true)
    expect(group.findComponent(BaseIconButton).exists()).toBe(true)
  })
})
