import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'

import BaseLotCodeInput from './BaseLotCodeInput.vue'

function inputs(wrapper: ReturnType<typeof mount>) {
  const [prefix, number] = wrapper.findAll('input')
  return { prefix: prefix!, number: number! }
}

describe('BaseLotCodeInput', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2027-01-08T10:00:00'))
  })
  afterEach(() => vi.useRealTimers())

  it('starts the prefix with the year of the device clock', () => {
    // case 7
    const wrapper = mount(BaseLotCodeInput)
    expect((inputs(wrapper).prefix.element as HTMLInputElement).value).toBe('OP-2027-')
  })

  it('shows the label and the hint of the preview, tied to the number field', () => {
    const wrapper = mount(BaseLotCodeInput)
    const label = wrapper.get('label')
    expect(label.text()).toBe('Código do lote')
    expect(label.attributes('for')).toBe(inputs(wrapper).number.attributes('id'))
    expect(wrapper.text()).toContain('O prefixo vem com o ano atual; edite para lotes de outro ano')
    expect(inputs(wrapper).prefix.attributes('aria-label')).toBe('Prefixo do código')
  })

  it('keeps only digits in the number, up to six', async () => {
    // case 8
    const number = ref('')
    const wrapper = mount({
      components: { BaseLotCodeInput },
      setup: () => ({ number }),
      template: '<BaseLotCodeInput v-model:number="number" />',
    })
    await inputs(wrapper).number.setValue('12a3-45678')
    expect(number.value).toBe('123456')
    expect((inputs(wrapper).number.element as HTMLInputElement).value).toBe('123456')
  })

  it('submits the full code on Enter', async () => {
    // case 9
    const wrapper = mount(BaseLotCodeInput)
    await inputs(wrapper).number.setValue('084')
    await inputs(wrapper).number.trigger('keydown', { key: 'Enter' })
    expect(wrapper.emitted('submit')).toEqual([['OP-2027-084']])
  })

  it('gives the button of the slot the same submit, with the prefix the parent never set', async () => {
    // Production 13 (review R16)
    const wrapper = mount({
      components: { BaseLotCodeInput },
      template: '<BaseLotCodeInput><template #append="{ submit }"><button class="search" @click="submit">Buscar</button></template></BaseLotCodeInput>',
    })
    await inputs(wrapper).number.setValue('008')
    await wrapper.get('.search').trigger('click')
    expect(wrapper.getComponent(BaseLotCodeInput).emitted('submit')).toEqual([['OP-2027-008']])
  })

  it('does not submit without a number', async () => {
    const wrapper = mount(BaseLotCodeInput)
    await inputs(wrapper).number.trigger('keydown', { key: 'Enter' })
    expect(wrapper.emitted('submit')).toBeUndefined()
  })

  it('keeps an edited prefix and uses it in the code', async () => {
    // case 10
    const prefix = ref<string>()
    const wrapper = mount({
      components: { BaseLotCodeInput },
      setup: () => ({ prefix }),
      template: '<BaseLotCodeInput v-model:prefix="prefix" number="12" @submit="$emit(\'code\', $event)" />',
    })
    await inputs(wrapper).prefix.setValue('OP-2026-')
    expect(prefix.value).toBe('OP-2026-')
    await inputs(wrapper).prefix.trigger('keydown', { key: 'Enter' })
    expect(wrapper.emitted('code')).toEqual([['OP-2026-12']])
  })

  it('selects the prefix when it gets focus, so another year is typed over it', async () => {
    const wrapper = mount(BaseLotCodeInput, { attachTo: document.body })
    const prefix = inputs(wrapper).prefix.element as HTMLInputElement
    const select = vi.spyOn(prefix, 'select')
    await inputs(wrapper).prefix.trigger('focus')
    expect(select).toHaveBeenCalled()
    wrapper.unmount()
  })
})
