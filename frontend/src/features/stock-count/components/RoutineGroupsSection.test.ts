import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseButton } from '@/shared/components'

import { ROUTINE_PREVIEW } from '../fixtures'
import type { RoutineFormGroup } from '../types'
import RoutineGroupsSection from './RoutineGroupsSection.vue'

const group = (n: number, name: string, overrides: Partial<RoutineFormGroup> = {}): RoutineFormGroup => ({
  id: `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`,
  name,
  itemCount: 10 + n,
  description: `Descrição ${n}`,
  isActive: true,
  ...overrides,
})
const GROUPS = [group(1, 'Insumos Secos'), group(2, 'Bebidas do Salão'), group(3, 'Descartáveis')]

describe('RoutineGroupsSection', () => {
  it('sums the groups up with the shared items', () => {
    // Stock-Count 09 · case 08
    const wrapper = mount(RoutineGroupsSection, { props: { groups: GROUPS, preview: ROUTINE_PREVIEW } })

    expect(wrapper.findAll('[data-part="routine-group"]')).toHaveLength(3)
    expect(wrapper.text()).toContain('11 insumos')
    expect(wrapper.get('[data-part="summary"]').text()).toBe(
      '3 grupos · 38 insumos únicos · 3 insumos aparecem em mais de um grupo e são contados uma vez.',
    )
    const add = wrapper.findAllComponents(BaseButton).find((button) => button.text() === 'Adicionar grupo')!
    expect(add.props('variant')).toBe('dashed')
  })

  it('leaves the sentence out without shared items, shows the empty block and the inactive badge', async () => {
    // Stock-Count 09 · case 09
    const plain = mount(RoutineGroupsSection, { props: { groups: GROUPS, preview: { ...ROUTINE_PREVIEW, shared_item_count: 0 } } })
    expect(plain.get('[data-part="summary"]').text()).toBe('3 grupos · 38 insumos únicos')

    const empty = mount(RoutineGroupsSection, { props: { groups: [], preview: null } })
    expect(empty.text()).toContain('Nenhum grupo na rotina')
    expect(empty.text()).toContain('Adicione ao menos um grupo ativo com insumos para salvar a rotina.')

    const inactive = mount(RoutineGroupsSection, { props: { groups: [group(4, 'Freezer', { isActive: false, itemCount: null })], preview: null } })
    expect(inactive.get('[data-part="routine-group"]').text()).toContain('Inativo')

    await plain.findAll('button').find((button) => button.text() === 'Remover')!.trigger('click')
    expect(plain.emitted('remove')).toEqual([[GROUPS[0]!.id]])
  })
})
