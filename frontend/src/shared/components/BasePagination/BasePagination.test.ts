import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BasePagination from './BasePagination.vue'

afterEach(() => {
  document.body.innerHTML = ''
})

function mountPagination(props: { page: number; pageSize: number; total: number }) {
  return mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(BasePagination, { ...props, 'onUpdate:page': (value: number) => emitted.push(value) }),
        ),
    },
    { attachTo: document.body },
  )
}

let emitted: number[] = []

function pageButtons(): string[] {
  return [...document.querySelectorAll('[data-part="pages"] > *')].map((el) => el.textContent?.trim() || '…')
}

const button = (label: string) => document.querySelector<HTMLButtonElement>(`button[aria-label="${label}"]`)!

describe('BasePagination', () => {
  it('renders nothing with a single page', () => {
    // case 14
    mountPagination({ page: 1, pageSize: 20, total: 20 })

    expect(document.querySelector('nav')).toBeNull()
  })

  it('renders nothing without items', () => {
    mountPagination({ page: 1, pageSize: 20, total: 0 })

    expect(document.querySelector('nav')).toBeNull()
  })

  it('shows the edges, the siblings and ellipses, with aria-current on the page', async () => {
    // case 15
    mountPagination({ page: 6, pageSize: 10, total: 120 })
    await flushPromises()

    expect(pageButtons()).toEqual(['1', '…', '5', '6', '7', '…', '12'])
    const current = document.querySelector('[aria-current="page"]')
    expect(current?.textContent?.trim()).toBe('6')
    expect(document.querySelector('nav')?.getAttribute('aria-label')).toBe('Paginação')
    expect(document.querySelector('[data-part="summary"]')?.textContent?.trim()).toBe('Página 6 de 12')
  })

  it('goes to the next page', async () => {
    // case 16
    emitted = []
    mountPagination({ page: 6, pageSize: 10, total: 120 })
    await flushPromises()

    button('Próxima página').click()
    await flushPromises()

    expect(emitted).toEqual([7])
  })

  it('keeps Página anterior focusable but disabled on the first page', async () => {
    // case 17
    emitted = []
    mountPagination({ page: 1, pageSize: 10, total: 120 })
    await flushPromises()

    const previous = button('Página anterior')
    previous.focus()
    previous.click()
    await flushPromises()

    expect(previous.getAttribute('aria-disabled')).toBe('true')
    expect(previous.disabled).toBe(false)
    expect(document.activeElement).toBe(previous)
    expect(emitted).toEqual([])
  })
})

describe('BasePagination root', () => {
  it('passes positioning classes to its <nav>', async () => {
    // case 38 (the index test cannot mount it without a BaseTooltipProvider)
    mount(
      { render: () => h(BaseTooltipProvider, () => h(BasePagination, { page: 1, pageSize: 10, total: 30, class: 'mt-4' })) },
      { attachTo: document.body },
    )
    await flushPromises()

    expect(document.querySelector('nav')?.classList.contains('mt-4')).toBe(true)
  })
})
