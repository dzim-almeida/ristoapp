import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { nextTick } from 'vue'

import BaseChipGroup from './BaseChipGroup.vue'

const DAYS = [
  { value: 'sun', label: 'DOM' },
  { value: 'mon', label: 'SEG' },
  { value: 'tue', label: 'TER' },
  { value: 'wed', label: 'QUA' },
]

function mountGroup(props: Record<string, unknown> = {}) {
  return mount(BaseChipGroup, {
    props: { options: DAYS, modelValue: [], legend: 'Dias da semana', ...props },
    attachTo: document.body,
  })
}

function chip(wrapper: ReturnType<typeof mountGroup>, label: string) {
  const found = wrapper.findAll('button').find((button) => button.text() === label)
  if (!found) throw new Error(`chip ${label} not found`)
  return found
}

function lastModel(wrapper: ReturnType<typeof mountGroup>): unknown {
  const events = wrapper.emitted('update:modelValue') ?? []
  return events.at(-1)?.[0]
}

afterEach(() => {
  document.body.innerHTML = ''
})

describe('BaseChipGroup', () => {
  it('emits the checked values in the order of the options', async () => {
    // UI 17 · case 06: "QUA" clicked before "SEG"
    const wrapper = mountGroup()

    await chip(wrapper, 'QUA').trigger('click')
    await wrapper.setProps({ modelValue: lastModel(wrapper) as string[] })
    await chip(wrapper, 'SEG').trigger('click')

    expect(lastModel(wrapper)).toEqual(['mon', 'wed'])
  })

  it('marks the checked chips as pressed', () => {
    const wrapper = mountGroup({ modelValue: ['mon'] })

    expect(chip(wrapper, 'SEG').attributes('aria-pressed')).toBe('true')
    expect(chip(wrapper, 'DOM').attributes('aria-pressed')).toBe('false')
  })

  it('removes a checked chip when clicked again', async () => {
    // UI 17 · case 07
    const wrapper = mountGroup({ modelValue: ['mon', 'wed'] })

    await chip(wrapper, 'SEG').trigger('click')

    expect(lastModel(wrapper)).toEqual(['wed'])
  })

  it('accepts zero checked chips', async () => {
    const wrapper = mountGroup({ modelValue: ['mon'] })

    await chip(wrapper, 'SEG').trigger('click')

    expect(lastModel(wrapper)).toEqual([])
  })

  it('moves the focus with the arrows and toggles with Space and Enter', async () => {
    // UI 17 · case 08
    const wrapper = mountGroup()
    const first = chip(wrapper, 'DOM')

    // The roving focus is wired: the group is the single Tab stop until a chip takes the focus,
    // then that chip is. jsdom does not move the focus of a Reka RovingFocusItem with the arrows
    // (docs/components/learn, reka-radio-arrows-jsdom): those are checked in the browser.
    await nextTick()
    expect(wrapper.get('[role="group"]').attributes('tabindex')).toBe('0')
    expect(wrapper.findAll('button').map((button) => button.attributes('tabindex'))).toEqual([
      '-1',
      '-1',
      '-1',
      '-1',
    ])
    await first.trigger('focus')
    expect(first.attributes('tabindex')).toBe('0')
    expect(chip(wrapper, 'SEG').attributes('tabindex')).toBe('-1')
    const second = chip(wrapper, 'SEG')

    // Space and Enter are the native activation of a <button>: the browser turns them into a
    // click, which jsdom does not do. The chip must be a real button, and its click toggles.
    expect(second.element.tagName).toBe('BUTTON')
    expect(second.attributes('type')).toBe('button')
    await second.trigger('click')
    expect(lastModel(wrapper)).toEqual(['mon'])
    await wrapper.setProps({ modelValue: ['mon'] })

    await second.trigger('click')
    expect(lastModel(wrapper)).toEqual([])
  })

  it('toggles nothing when disabled', async () => {
    // UI 17 · case 09
    const wrapper = mountGroup({ disabled: true })

    await chip(wrapper, 'SEG').trigger('click')

    expect(wrapper.emitted('update:modelValue')).toBeUndefined()
    for (const button of wrapper.findAll('button')) {
      expect(button.attributes()).toHaveProperty('disabled')
    }
  })

  it('shows the invalid state', () => {
    // UI 17 · case 10
    const wrapper = mountGroup({ invalid: true })

    const group = wrapper.get('[role="group"]')
    expect(group.attributes('aria-invalid')).toBe('true')
    expect(chip(wrapper, 'DOM').classes()).toContain('border-danger')
  })

  it('is not invalid by default', () => {
    const wrapper = mountGroup()

    expect(wrapper.get('[role="group"]').attributes('aria-invalid')).toBeUndefined()
    expect(chip(wrapper, 'DOM').classes()).not.toContain('border-danger')
  })

  it('names the group with the legend', () => {
    // UI 17 · case 11
    const wrapper = mountGroup()

    expect(wrapper.get('[role="group"]').attributes('aria-label')).toBe('Dias da semana')
  })
})
