import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import type { HistoryState, Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { CATEGORIES, GROUPS, group, page } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn, testRouter } from '../test-support/test-utils'
import GroupsView from './GroupsView.vue'

let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(stockCountService, 'listGroups').mockResolvedValue(page(GROUPS))
  vi.spyOn(stockCountService, 'listCategoryOptions').mockResolvedValue(CATEGORIES)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountView(role: Role, state: HistoryState = {}) {
  signIn(role)
  router = testRouter()
  await router.push({ path: '/contagem/grupos', state })
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(GroupsView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
}

describe('GroupsView', () => {
  it('shows the admin the list with "Novo grupo" and the footer', async () => {
    await mountView('admin')

    expect(wrapper!.get('h1').text()).toBe('Grupos de Insumos')
    expect(wrapper!.text()).toContain('Agrupe insumos por local ou tipo e defina a ordem em que serão contados.')
    expect(wrapper!.findAll('button').map((button) => button.text())).toContain('Novo grupo')
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 5 de 5 grupos')
  })

  it('shows the stockist the list without "Novo grupo" nor actions', async () => {
    // Stock-Count 08 · case 30
    await mountView('stockist')

    expect(wrapper!.findAll('button').map((button) => button.text())).not.toContain('Novo grupo')
    expect(wrapper!.findAll('tbody a')).toHaveLength(0)
    expect(wrapper!.findAll('tbody button')).toHaveLength(0)
  })

  it('shows the notice of the save and inactivates from the menu', async () => {
    const patch = vi.spyOn(stockCountService, 'setGroupStatus').mockResolvedValue(group({ is_active: false }))
    await mountView('admin', { notice: 'Grupo criado.' })
    expect(wrapper!.text()).toContain('Grupo criado.')
    // Read once: a reload does not show it again
    expect(router.options.history.state.notice).toBeNull()

    await wrapper!.findAll('tbody tr')[0]!.get('button').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((item) => item.textContent?.includes('Inativar grupo'))!.click()
    await flushPromises()

    expect(patch).toHaveBeenCalledWith(GROUPS[0]!.id, false)
    expect(wrapper!.text()).toContain('Grupo inativado.')
  })
})

describe('GroupsView on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('keeps the search fixed at the top over the cards', async () => {
    // Stock-Count 13 · case 15
    mockScreenWidth(390)
    await mountView('admin')

    const bar = wrapper!.get('[data-part="groups-filters"]')
    expect(bar.classes()).toEqual(expect.arrayContaining(['max-sm:sticky', 'max-sm:top-16']))
    expect(bar.find('input[type="search"]').exists()).toBe(true)
    expect(bar.find('[data-part="filters-button"]').exists()).toBe(true)
    expect(wrapper!.findAll('[data-part="card"]')).toHaveLength(5)
  })
})
