import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import type { RecipeCorrections, UnitChangeRecipe } from '../schemas/unit-change.schema'
import { unitChangeRecipe } from './unit-change.fixtures'
import UnitChangeRecipesTable from './UnitChangeRecipesTable.vue'

async function mountTable(recipes: UnitChangeRecipe[], corrections: RecipeCorrections = {}) {
  const wrapper = mount(UnitChangeRecipesTable, {
    attachTo: document.body,
    props: {
      recipes,
      modelValue: corrections,
      'onUpdate:modelValue': (modelValue: RecipeCorrections) => wrapper.setProps({ modelValue }),
    },
  })
  await flushPromises()
  return wrapper
}

describe('UnitChangeRecipesTable', () => {
  it('marks a recipe whose cost moved 5% or more', async () => {
    // case 7
    const below = await mountTable([unitChangeRecipe({ deviation_percent: '4.90' })])
    expect(below.text()).not.toContain('%')
    expect(below.find('[data-part="deviation-note"]').exists()).toBe(false)

    const up = await mountTable([unitChangeRecipe({ deviation_percent: '5.00' })])
    expect(up.get('[data-part="new-cost"]').text()).toContain('+5%')
    expect(up.get('[data-part="deviation-note"]').text()).toContain('1 ficha mudou de custo')

    const down = unitChangeRecipe({ recipe_id: '22222222-2222-4222-8222-222222222222', deviation_percent: '-12.34' })
    const two = await mountTable([unitChangeRecipe({ deviation_percent: '66.67' }), down])
    expect(two.findAll('[data-part="new-cost"]').map((cell) => cell.text())).toEqual(['R$ 10,00 +66,7%', 'R$ 10,00 -12,3%'])
    expect(two.get('[data-part="deviation-note"]').text()).toContain('2 fichas mudaram de custo')
  })

  it('leaves a zeroed quantity empty, with its message', async () => {
    // case 8
    const wrapper = await mountTable([unitChangeRecipe({ new_quantity: '0.000', deviation_percent: '-100.00', is_zero: true })])
    const input = wrapper.get<HTMLInputElement>('input[aria-label="Nova quantidade em Pizza"]')
    expect(input.element.value).toBe('')
    expect(input.attributes('aria-invalid')).toBe('true')
    expect(wrapper.get(`[id="${input.attributes('aria-describedby')}"]`).text()).toBe('A quantidade ficou zerada. Informe a nova.')
    expect(wrapper.find('[data-part="deviation-note"]').exists()).toBe(false)
  })

  it('does not calculate the cost of a corrected quantity', async () => {
    // case 9
    const recipe = unitChangeRecipe({ deviation_percent: '66.67' })
    const wrapper = await mountTable([recipe])
    expect(wrapper.emitted('update:modelValue')).toBeUndefined() // opening the screen corrects nothing
    const input = wrapper.get<HTMLInputElement>('input')
    expect(input.element.value).toBe('1')
    await input.trigger('focus')
    input.element.value = '2,5'
    await input.trigger('input')
    await flushPromises()
    expect(wrapper.emitted('update:modelValue')!.at(-1)).toEqual([{ [recipe.recipe_id]: '2.500' }])
    expect(wrapper.get('[data-part="new-cost"]').text()).toBe('Calculado ao trocar')
  })

  it('says when no recipe uses the item, and which one is inactive', async () => {
    expect((await mountTable([])).text()).toContain('Nenhuma ficha usa este insumo.')
    const wrapper = await mountTable([unitChangeRecipe({ is_active: false, old_line_cost: null })])
    expect(wrapper.text()).toContain('Inativa')
    expect(wrapper.text()).toContain('Sem custo')
  })
})
