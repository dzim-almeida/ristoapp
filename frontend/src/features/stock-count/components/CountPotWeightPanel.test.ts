import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseDecimalInput } from '@/shared/components'

import CountPotWeightPanel from './CountPotWeightPanel.vue'

const mountPanel = (keypad: boolean) => mount(CountPotWeightPanel, { props: { itemName: 'Creme de Confeiteiro', code: 'L-0240', keypad } })
const tap = (wrapper: ReturnType<typeof mountPanel>, text: string) => wrapper.findAll('button').find((node) => node.text() === text)!.trigger('click')

describe('CountPotWeightPanel', () => {
  it('takes the weight from the pad of the screen in the measure mode, with no field', async () => {
    // Stock-Count 70 · case 16
    const wrapper = mountPanel(true)
    expect(wrapper.find('input').exists()).toBe(false)
    // Revisão 4: which pot to weigh
    expect(wrapper.get('[data-part="pot-item"]').text()).toBe('Creme de Confeiteiro')
    expect(wrapper.text()).toContain('Lote inteiro · L-0240')
    await tap(wrapper, 'Salvar peso')
    expect(wrapper.get('[role="alert"]').text()).toBe('Informe o peso do conteúdo.')

    for (const key of ['1', ',', '2']) await tap(wrapper, key)
    window.dispatchEvent(new KeyboardEvent('keydown', { key: '5' }))
    await wrapper.vm.$nextTick()
    expect(wrapper.get('[data-part="typed-weight"]').text()).toContain('1,25 kg')
    await tap(wrapper, 'Salvar peso')
    expect(wrapper.emitted('save')).toEqual([['1.25', 'kg']])

    await tap(wrapper, 'g')
    expect(wrapper.get('[aria-label="Vírgula"]').attributes('disabled')).toBeDefined()
  })

  it('keeps the field outside the mode', async () => {
    const wrapper = mountPanel(false)
    expect(wrapper.findComponent(BaseDecimalInput).exists()).toBe(true)
    window.dispatchEvent(new KeyboardEvent('keydown', { key: '5' }))
    await wrapper.vm.$nextTick()
    expect(wrapper.find('[data-part="typed-weight"]').exists()).toBe(false)
  })
})
