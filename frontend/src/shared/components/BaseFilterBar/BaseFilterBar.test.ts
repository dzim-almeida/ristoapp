import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, ref } from 'vue'

import BaseFilterBar from './BaseFilterBar.vue'

// jsdom lays nothing out: the widths come from here, and the observer is driven by hand
let observed: (() => void)[] = []
let watched: Element[] = []
class FakeResizeObserver {
  private readonly callback: () => void
  constructor(callback: () => void) {
    this.callback = callback
  }
  observe(element: Element) {
    observed.push(this.callback)
    watched.push(element)
  }
  unobserve(element: Element) {
    watched = watched.filter((item) => item !== element)
  }
  disconnect() {}
}

let wrapper: VueWrapper | undefined

beforeEach(() => {
  observed = []
  watched = []
  vi.stubGlobal('ResizeObserver', FakeResizeObserver)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.unstubAllGlobals()
})

/** A bar with filters of the given widths and an end of `end` px (0 = no end). */
function mountBar({ filters = [176, 192], end = 120 } = {}) {
  wrapper = mount(BaseFilterBar, {
    slots: {
      search: () => h('input', { 'data-test': 'search' }),
      default: () => filters.map((width, index) => h('div', { 'data-test': `filter-${index}`, 'data-width': width })),
      ...(end ? { end: () => h('p', { 'data-test': 'count', 'data-width': end }, 'Exibindo 4') } : {}),
    },
    attachTo: document.body,
  })
  for (const element of (wrapper.element as HTMLElement).querySelectorAll<HTMLElement>('[data-width]')) {
    Object.defineProperty(element, 'offsetWidth', { value: Number(element.dataset.width), configurable: true })
  }
  const endPart = (wrapper.element as HTMLElement).querySelector<HTMLElement>('[data-part="end"]')
  if (endPart) Object.defineProperty(endPart, 'offsetWidth', { value: end, configurable: true })
  return wrapper
}

function resize(width: number) {
  Object.defineProperty(wrapper!.element, 'clientWidth', { value: width, configurable: true })
  for (const callback of observed) callback()
  return flushPromises()
}

// 256 (search) + 176 + 12 + 192 (filters) + 120 (end) + 2 gaps of 12 = 780
describe('BaseFilterBar', () => {
  it('keeps everything on one line when it fits', async () => {
    // UI 15 · case 01
    mountBar()
    await resize(780)
    expect(wrapper!.attributes('data-layout')).toBe('inline')
  })

  it('puts the search on a line of its own and the filters below when it does not fit', async () => {
    // UI 15 · case 02
    mountBar()
    await resize(779)
    expect(wrapper!.attributes('data-layout')).toBe('stacked')
    expect(wrapper!.get('[data-part="search"]').classes()).toContain('md:basis-full')
  })

  it('follows the width of the bar', async () => {
    // UI 15 · case 03
    mountBar()
    await resize(600)
    expect(wrapper!.attributes('data-layout')).toBe('stacked')
    await resize(1200)
    expect(wrapper!.attributes('data-layout')).toBe('inline')
  })

  it('leaves the end out of the bar and of the count when not given', async () => {
    // UI 15 · case 04: 256 + 176 + 12 + 192 + 12 = 648
    mountBar({ end: 0 })
    expect(wrapper!.find('[data-part="end"]').exists()).toBe(false)
    await resize(648)
    expect(wrapper!.attributes('data-layout')).toBe('inline')
  })

  it('puts each slot in its part', () => {
    // UI 15 · case 05
    mountBar()
    expect(wrapper!.find('[data-part="search"] [data-test="search"]').exists()).toBe(true)
    expect(wrapper!.get('[data-part="filters"]').findAll('[data-test^="filter-"]')).toHaveLength(2)
    expect(wrapper!.get('[data-part="end"] [data-test="count"]').text()).toBe('Exibindo 4')
  })

  it('moves the end to the line of the search when it does not fit beside the filters', async () => {
    // UI 15 · case 09: filters 176 + 12 + 192 and the end 120 need 512 on the second line
    mountBar()
    await resize(512)
    expect(wrapper!.attributes('data-layout')).toBe('stacked')
    await resize(511)
    expect(wrapper!.attributes('data-layout')).toBe('split')
    expect(wrapper!.get('[data-part="end"]').classes()).toContain('md:order-2')
    expect(wrapper!.get('[data-part="filters"]').classes()).toEqual(expect.arrayContaining(['md:order-3', 'md:basis-full']))
  })

  it('leaves the padding of the bar out of the room', async () => {
    // UI 15 · case 08: 780 fit, but 20 px of padding on each side leave 760
    mountBar()
    wrapper!.element.setAttribute('style', 'padding-left: 20px; padding-right: 20px')
    await resize(800)
    expect(wrapper!.attributes('data-layout')).toBe('stacked')
    await resize(820)
    expect(wrapper!.attributes('data-layout')).toBe('inline')
  })

  it('watches the end that shows up after the mount', async () => {
    // UI 15 · case 07: "Aceitar todas" appears once the products load
    const show = ref(false)
    const Host = defineComponent(() => () =>
      h(BaseFilterBar, null, {
        search: () => h('input'),
        default: () => h('div', { 'data-width': 176 }),
        ...(show.value ? { end: () => h('button', 'Aceitar todas') } : {}),
      }),
    )
    wrapper = mount(Host, { attachTo: document.body })
    show.value = true
    await flushPromises()
    const endPart = wrapper.get('[data-part="end"]').element
    expect(watched).toContain(endPart)
    Object.defineProperty(endPart, 'offsetWidth', { value: 400, configurable: true })
    for (const element of (wrapper.element as HTMLElement).querySelectorAll<HTMLElement>('[data-width]')) {
      Object.defineProperty(element, 'offsetWidth', { value: Number(element.dataset.width), configurable: true })
    }
    // 256 + 176 + 400 + 2 gaps of 12 = 856
    await resize(855)
    expect(wrapper.attributes('data-layout')).toBe('stacked')
  })
})
