import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import BaseBreadcrumb, { type BreadcrumbItem } from './BaseBreadcrumb.vue'

const empty = { render: () => null }
const router = createRouter({
  history: createMemoryHistory(),
  routes: [
    { path: '/', name: 'painel', component: empty },
    { path: '/estoque', name: 'estoque', component: empty },
  ],
})

const THREE_ITEMS: BreadcrumbItem[] = [
  { label: 'Início', to: { name: 'painel' } },
  { label: 'Estoque', to: { name: 'estoque' } },
  { label: 'Item' },
]

function mountBreadcrumb(items = THREE_ITEMS, compact = false) {
  return mount(BaseBreadcrumb, { props: { items, compact }, global: { plugins: [router] } })
}

describe('BaseBreadcrumb', () => {
  it('is a labelled navigation with the current page last', () => {
    // UI-03 case 05
    const wrapper = mountBreadcrumb()

    const nav = wrapper.get('nav')
    expect(nav.attributes('aria-label')).toBe('Caminho de navegação')
    const entries = nav.findAll('ol > li')
    expect(entries).toHaveLength(3)
    expect(entries[0]!.get('a').attributes('href')).toBe('/')
    expect(entries[1]!.get('a').attributes('href')).toBe('/estoque')
    expect(entries[2]!.find('a').exists()).toBe(false)
    const current = entries[2]!.get('[aria-current="page"]')
    expect(current.text()).toBe('Item')
    expect(current.attributes('title')).toBe('Item')
  })

  it('separates the items with hidden icons', () => {
    // UI-03 case 06
    const wrapper = mountBreadcrumb()

    const separators = wrapper.findAll('svg')
    expect(separators).toHaveLength(2)
    for (const separator of separators) expect(separator.attributes('aria-hidden')).toBe('true')
  })

  it('hides the previous items below 640 px when compact', () => {
    const wrapper = mountBreadcrumb(THREE_ITEMS, true)

    const entries = wrapper.findAll('li')
    expect(entries[0]!.classes()).toContain('max-sm:hidden')
    expect(entries[1]!.classes()).toContain('max-sm:hidden')
    expect(entries[2]!.classes()).not.toContain('max-sm:hidden')
  })
})
