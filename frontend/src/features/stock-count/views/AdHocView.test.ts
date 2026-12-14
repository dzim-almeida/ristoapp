import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { RouterView } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseCheckbox, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import CountKindCards from '../components/CountKindCards.vue'

import { CATEGORIES, executionDetail, GROUP_OPTIONS, ITEM_OPTIONS, page, RESPONSIBLES, SELECTION_PREVIEW } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn, testRouter } from '../test-support/test-utils'
import AdHocView from './AdHocView.vue'

const SELF_ID = '99999999-9999-4999-8999-999999999999'
let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(stockCountService, 'listCategoryOptions').mockResolvedValue(CATEGORIES)
  vi.spyOn(stockCountService, 'listGroupOptions').mockResolvedValue(GROUP_OPTIONS)
  vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
  vi.spyOn(stockCountService, 'previewSelection').mockResolvedValue(SELECTION_PREVIEW)
  vi.spyOn(stockCountService, 'searchItems').mockResolvedValue(page(ITEM_OPTIONS))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(role: Role = 'admin') {
  signIn(role)
  const router = testRouter()
  router.addRoute({ path: '/contagem/avulsa-tela', name: 'ad-hoc-screen', component: AdHocView })
  await router.push('/contagem/avulsa-tela')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
  return router
}

const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)!
/** "Completa" is the scope `all`; the other three are the tabs of "Parcial" (Stock-Count 37 §8.3). */
async function scope(value: string) {
  const cards = wrapper!.getComponent(CountKindCards)
  if (value === 'all') {
    cards.vm.$emit('update:modelValue', 'complete')
  } else {
    if (cards.props('modelValue') === 'complete') cards.vm.$emit('update:modelValue', 'partial')
    await flushPromises()
    wrapper!.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', value)
  }
  await flushPromises()
}
const check = async (index: number) => {
  wrapper!.findAllComponents(BaseCheckbox)[index]!.vm.$emit('update:modelValue', true)
  await flushPromises()
}

describe('AdHocView', () => {
  it('sends the right selection for each scope', async () => {
    // Stock-Count 09 · case 38
    const create = vi.spyOn(stockCountService, 'createExecution').mockResolvedValue(executionDetail())
    const sent = async () => {
      await button('Iniciar contagem').trigger('click')
      await flushPromises()
      return create.mock.lastCall![0]
    }
    await mountView()
    expect(wrapper!.get('h1').text()).toBe('Nova Contagem Avulsa')
    // F15 (2026-12-04): it opens on the complete count, not on an empty "Grupos"
    expect(wrapper!.getComponent(CountKindCards).props('modelValue')).toBe('complete')

    await scope('groups')
    await check(0)
    expect(await sent()).toMatchObject({ scope: 'groups', group_ids: [GROUP_OPTIONS[0]!.id], responsible_id: SELF_ID, modality: 'blind', start: true })

    await mountView()
    await scope('all')
    expect(await sent()).toEqual({ scope: 'all', responsible_id: SELF_ID, modality: 'blind', instructions: null, start: true })

    await mountView()
    await scope('categories')
    await check(1)
    expect(await sent()).toMatchObject({ scope: 'categories', category_ids: [CATEGORIES[1]!.id] })

    await mountView()
    await scope('items')
    wrapper!.get('input[type="search"]').setValue('cerveja')
    await new Promise((resolve) => setTimeout(resolve, 350))
    await flushPromises()
    await check(0)
    expect(wrapper!.get('[data-part="scope-total"]').text()).toBe('1 insumo selecionado')
    expect(await sent()).toMatchObject({ scope: 'items', item_ids: [ITEM_OPTIONS[0]!.id] })
  })

  it('saves a draft, and asks for a choice before sending an empty one', async () => {
    const create = vi.spyOn(stockCountService, 'createExecution').mockResolvedValue(executionDetail())
    await mountView('stockist')
    await scope('groups')

    await button('Salvar rascunho').trigger('click')
    await flushPromises()
    expect(create).not.toHaveBeenCalled()
    expect(wrapper!.get('[data-part="selection-error"]').text()).toBe('Escolha ao menos um grupo.')

    await check(0)
    await button('Salvar rascunho').trigger('click')
    await flushPromises()
    expect(create).toHaveBeenCalledWith(expect.objectContaining({ responsible_id: null, modality: null, start: false }))
  })

  it('shows the loading and the error states', async () => {
    // Stock-Count 09 · case 39
    vi.mocked(stockCountService.listGroupOptions).mockReturnValue(new Promise(() => {}))
    await mountView()
    expect(wrapper!.find('[aria-hidden="true"] .animate-pulse, .animate-pulse').exists()).toBe(true)
    expect(button('Iniciar contagem').attributes()).toHaveProperty('disabled')
    wrapper!.unmount()

    vi.mocked(stockCountService.listGroupOptions).mockRejectedValue(new Error('Network Error'))
    await mountView()
    expect(wrapper!.text()).toContain('Não foi possível carregar as opções')
    expect(button('Tentar novamente')).toBeDefined()
  })

  it('warns when the preview of the complete count says no group counts in the CMV, and turns both buttons off', async () => {
    // Stock-Count 37 · case 06
    vi.mocked(stockCountService.previewSelection).mockRejectedValue(new ApiError(422, 'COUNT_NO_CMV_GROUPS', 'x'))
    await mountView()
    await new Promise((resolve) => setTimeout(resolve, 450))
    await flushPromises()

    expect(wrapper!.text()).toContain('Nenhum grupo conta no CMV')
    expect(wrapper!.get('[data-part="complete-notice"] a').attributes('href')).toBe('/estoque/grupos')
    expect(button('Iniciar contagem').attributes()).toHaveProperty('disabled')
    expect(button('Salvar rascunho').attributes()).toHaveProperty('disabled')
  })

  it('turns "Iniciar contagem" off for a selection over the limit', async () => {
    vi.mocked(stockCountService.previewSelection).mockResolvedValue({ item_count: 1240, skipped_inactive: 0, groups: [], too_large: true })
    await mountView()
    await scope('groups')
    await check(0)
    await new Promise((resolve) => setTimeout(resolve, 450))
    await flushPromises()

    expect(wrapper!.text()).toContain('A seleção passa de 1.000 insumos. Divida em mais de uma contagem.')
    expect(button('Iniciar contagem').attributes()).toHaveProperty('disabled')
  })
})

describe('AdHocView on a tablet (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())
  const summaryBeforeScope = () => {
    const summary = document.querySelector('[aria-labelledby="summary-title"]')!
    const scopeCard = document.querySelector('[aria-labelledby="scope-title"]')!
    return Boolean(summary.compareDocumentPosition(scopeCard) & Node.DOCUMENT_POSITION_FOLLOWING)
  }

  it('puts the summary before "O que contar" on a tablet, after it on a desktop', async () => {
    // Stock-Count 13 · case 17
    mockScreenWidth(768)
    await mountView()
    expect(document.querySelectorAll('[aria-labelledby="summary-title"]')).toHaveLength(1)
    expect(summaryBeforeScope()).toBe(true)
    wrapper!.unmount()
    wrapper = undefined
    document.body.innerHTML = ''

    mockScreenWidth(1280)
    await mountView()
    expect(summaryBeforeScope()).toBe(false)
  })
})
