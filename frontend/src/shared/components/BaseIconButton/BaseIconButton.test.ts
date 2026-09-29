import { Bell } from '@lucide/vue'
import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BaseIconButton from './BaseIconButton.vue'

let mounted: VueWrapper | undefined

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})

/** The tooltip needs a provider above it, as the MainLayout gives (UI-03 §10.4). */
function mountButton(props: Record<string, unknown>, onClick = vi.fn()) {
  mounted = mount(
    {
      components: { BaseIconButton, BaseTooltipProvider },
      setup: () => ({ props, onClick, Bell }),
      template: `
        <BaseTooltipProvider>
          <BaseIconButton v-bind="props" :icon="Bell" class="ml-2" @click="onClick" />
        </BaseTooltipProvider>`,
    },
    { attachTo: document.body },
  )
  return { button: document.querySelector('button')!, onClick }
}

describe('BaseIconButton', () => {
  it('is a named button with a hidden icon', () => {
    // UI-03 case 03
    const { button } = mountButton({ label: 'Notificações' })

    expect(button.getAttribute('type')).toBe('button')
    expect(button.getAttribute('aria-label')).toBe('Notificações')
    expect(button.querySelector('svg')?.getAttribute('aria-hidden')).toBe('true')
  })

  it('stays focusable when disabled, without emitting clicks', () => {
    // UI-03 case 04
    const { button, onClick } = mountButton({ label: 'Notificações (em breve)', disabled: true })

    expect(button.getAttribute('aria-disabled')).toBe('true')
    expect(button.hasAttribute('disabled')).toBe(false)
    button.focus()
    expect(document.activeElement).toBe(button)

    button.click()
    expect(onClick).not.toHaveBeenCalled()
  })

  it('emits clicks when enabled', () => {
    const { button, onClick } = mountButton({ label: 'Abrir menu' })

    button.click()

    expect(onClick).toHaveBeenCalledOnce()
  })

  it('passes positioning classes to the button', () => {
    // UI-01 R7: the component has no element of its own around the button
    const { button } = mountButton({ label: 'Abrir menu' })

    expect(button.classList.contains('ml-2')).toBe(true)
  })

  it('turns the icon neutral on hover by default', () => {
    const { button } = mountButton({ label: 'Abrir menu' })

    expect(button.classList.contains('hover:text-text')).toBe(true)
    expect(button.classList.contains('hover:text-brand')).toBe(false)
  })

  it('turns the icon red on hover with the brand hover tone', () => {
    // UI-03 revision 5: the close button of the drawer
    const { button } = mountButton({ label: 'Fechar', hoverTone: 'brand' })

    expect(button.classList.contains('hover:text-brand')).toBe(true)
    expect(button.classList.contains('hover:text-text')).toBe(false)
  })
})

