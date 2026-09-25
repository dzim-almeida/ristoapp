import { mount } from '@vue/test-utils'
import { Star } from '@lucide/vue'
import { describe, expect, it } from 'vitest'
import type { Component } from 'vue'

import * as components from './index'

// Props each component needs to render; the rest renders with defaults
const requiredProps: Record<string, Record<string, unknown>> = {
  BaseField: { label: 'Campo' },
  BaseIconTile: { icon: Star },
  BaseLink: { href: '/termos' },
  BaseSectionHeader: { title: 'Seção' },
}

const names = Object.keys(components) as (keyof typeof components)[]

describe('shared/components', () => {
  it('exports the 13 base components', () => {
    expect(names).toHaveLength(13)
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
