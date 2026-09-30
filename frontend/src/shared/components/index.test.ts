import { mount } from '@vue/test-utils'
import { Star } from '@lucide/vue'
import { describe, expect, it } from 'vitest'
import type { Component } from 'vue'

import * as components from './index'

// Props each component needs to render; the rest renders with defaults
const requiredProps: Record<string, Record<string, unknown>> = {
  BaseBreadcrumb: { items: [{ label: 'Início' }] },
  BaseEmptyState: { title: 'Nada por aqui' },
  BaseField: { label: 'Campo' },
  BaseIconTile: { icon: Star },
  BaseLink: { href: '/termos' },
  BaseSectionHeader: { title: 'Seção' },
}

// Components without a root element of their own, with the reason
const noRootElement: Record<string, string> = {
  // reka-ui renders only the trigger from the slot and the teleported content:
  // positioning classes go on the trigger itself (UI-02 §10.1)
  BaseDropdownMenu: 'renders the trigger slot and teleported content',
  // The tooltip is teleported; the provider only gives context (UI-03 §10.4)
  BaseTooltip: 'renders its trigger slot and teleported content',
  BaseTooltipProvider: 'renders only its slot',
  // Wraps the <button> in a BaseTooltip; classes reach the button through $attrs
  // (checked in BaseIconButton.test.ts)
  BaseIconButton: 'root is the tooltip around the button',
  // The panel and the overlay are teleported (UI-03 §10.5)
  BaseDrawer: 'renders only teleported content',
}

// Parts that only render inside an open BaseDropdownMenu (they inject its context);
// their single root is checked in BaseDropdownMenu.test.ts
const menuParts = [
  'BaseDropdownMenuItem',
  'BaseDropdownMenuLabel',
  'BaseDropdownMenuRadioGroup',
  'BaseDropdownMenuRadioItem',
  'BaseDropdownMenuSeparator',
]

const allNames = Object.keys(components) as (keyof typeof components)[]
const names = allNames.filter((name) => !(name in noRootElement) && !menuParts.includes(name))

describe('shared/components', () => {
  it('exports the 26 base components', () => {
    expect(allNames).toHaveLength(26)
  })

  // A single root element is what lets screens pass positioning classes (UI-01 R7).
  // A template comment before the root, for example, turns it into a fragment.
  it.each(names)('%s passes positioning classes to its root element', (name) => {
    const wrapper = mount(components[name] as Component, {
      props: requiredProps[name] ?? {},
      attrs: { class: 'mt-4' },
      slots: { default: 'conteúdo' },
    })

    expect(wrapper.element.nodeType).toBe(Node.ELEMENT_NODE)
    expect(wrapper.classes()).toContain('mt-4')
  })
})
