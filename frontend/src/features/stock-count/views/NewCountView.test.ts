import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { RouterView } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseCheckbox, BaseSegmentedControl, BaseSelect, BaseTooltipProvider } from '@/shared/components'

import CountKindCards from '../components/CountKindCards.vue'

import { executionDetail, ITEM_GROUP_OPTIONS, ITEM_OPTIONS, page, RESPONSIBLES, SELECTION_PREVIEW } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn, testRouter } from '../test-support/test-utils'
import NewCountView from './NewCountView.vue'

const SELF_ID = '99999999-9999-4999-8999-999999999999'
let wrapper: VueWrapper | undefined

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.spyOn(stockCountService, 'listItemGroupOptions').mockResolvedValue(ITEM_GROUP_OPTIONS)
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
  router.addRoute({ path: '/contagem/nova-tela', name: 'new-count-screen', component: NewCountView })
  await router.push('/contagem/nova-tela')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
  return router
}

const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)!
/** "Completa" is the scope `all`; the other two are the tabs of "Parcial" (Stock-Count 55 §8.3). */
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

const COOK = RESPONSIBLES.find((person) => person.role === 'cook')!
const STOCKIST = RESPONSIBLES.find((person) => person.role === 'stockist')!
const GROUP_A = ITEM_GROUP_OPTIONS[0]!.id
const GROUP_B = ITEM_GROUP_OPTIONS[1]!.id

const nameInput = () => wrapper!.get('input[placeholder^="Ex.: Câmara"]')
const typeName = async (text: string) => {
  await nameInput().setValue(text)
  await flushPromises()
}
const settle = async (ms = 450) => {
  await new Promise((resolve) => setTimeout(resolve, ms))
  await flushPromises()
}
/** The selects of the cards section; the count's responsible has no accessible `label` prop. */
const cardSelects = () => wrapper!.findAllComponents(BaseSelect).filter((select) => String(select.props('label') ?? '').startsWith('Responsável do grupo'))
const countSelect = () => wrapper!.findAllComponents(BaseSelect).find((select) => !String(select.props('label') ?? '').startsWith('Responsável do grupo'))!
const clickStart = async () => {
  await button('Iniciar contagem').trigger('click')
  await flushPromises()
}

describe('NewCountView', () => {
  it('asks for a name before creating, and sends it trimmed with the complete count', async () => {
    // Stock-Count 55 · cases 01 and 02
    const create = vi.spyOn(stockCountService, 'createExecution').mockResolvedValue(executionDetail())
    await mountView()
    expect(wrapper!.get('h1').text()).toBe('Nova Contagem')
    expect(wrapper!.text()).toContain('Dê um nome, escolha o que contar e quem conta cada grupo.')
    // F15 (2026-12-04): it opens on the complete count
    expect(wrapper!.getComponent(CountKindCards).props('modelValue')).toBe('complete')

    await clickStart()
    expect(create).not.toHaveBeenCalled()
    expect(wrapper!.get('[data-field="name"]').text()).toContain('Dê um nome à contagem.')

    await typeName('  Câmara fria  ')
    await clickStart()
    expect(create).toHaveBeenCalledTimes(1)
    expect(create.mock.lastCall![0]).toEqual({ scope: 'all', name: 'Câmara fria', responsible_id: SELF_ID, modality: 'blind', instructions: null, start: true })
  })

  it('opens "Parcial" on the item groups, then the items, and asks the preview for the chosen groups', async () => {
    // Stock-Count 55 · cases 03 and 04
    await mountView()
    await scope('item_groups')
    expect(wrapper!.findAll('[data-part="scope-tabs"] [role="radio"]').map((radio) => radio.text())).toEqual(['Grupos de insumo', 'Insumos'])
    expect(wrapper!.get('[data-part="scope-help"]').text()).toBe('Entram todos os insumos de cada grupo escolhido, contem ou não no CMV.')

    await check(0)
    await check(1)
    await settle()
    expect(stockCountService.previewSelection).toHaveBeenLastCalledWith({ scope: 'item_groups', item_group_ids: [GROUP_A, GROUP_B] })
  })

  it('sends the items of the "Insumos" tab', async () => {
    // Stock-Count 09 · case 38, in the new tabs
    const create = vi.spyOn(stockCountService, 'createExecution').mockResolvedValue(executionDetail())
    await mountView()
    await typeName('Bebidas')
    await scope('items')
    wrapper!.get('input[type="search"]').setValue('cerveja')
    await settle(350)
    await check(0)
    expect(wrapper!.get('[data-part="scope-total"]').text()).toBe('1 insumo selecionado')
    await clickStart()
    expect(create.mock.lastCall![0]).toMatchObject({ scope: 'items', item_ids: [ITEM_OPTIONS[0]!.id], name: 'Bebidas' })
  })

  it('offers an item without a category in the "Insumos" tab', async () => {
    vi.mocked(stockCountService.searchItems).mockResolvedValue(page([{ ...ITEM_OPTIONS[0]!, category: null }]))
    await mountView()
    await scope('items')
    wrapper!.get('input[type="search"]').setValue('suco')
    await settle(350)
    expect(wrapper!.findAll('[data-part="item-result"]').map((row) => row.text())).toEqual([expect.stringMatching(/Suco de Laranja 1 L\s*Sem categoria/)])
  })

  it('saves a draft, and asks for a choice before sending an empty one', async () => {
    const create = vi.spyOn(stockCountService, 'createExecution').mockResolvedValue(executionDetail())
    await mountView('stockist')
    await typeName('Rascunho')
    await scope('item_groups')

    await button('Salvar rascunho').trigger('click')
    await flushPromises()
    expect(create).not.toHaveBeenCalled()
    expect(wrapper!.get('[data-part="selection-error"]').text()).toBe('Escolha ao menos um grupo de insumo.')

    await check(0)
    await button('Salvar rascunho').trigger('click')
    await flushPromises()
    expect(create).toHaveBeenCalledWith(expect.objectContaining({ responsible_id: null, modality: null, start: false, name: 'Rascunho' }))
  })

  it('shows the loading and the error states of the item groups', async () => {
    // Stock-Count 55 · case 05
    vi.mocked(stockCountService.listItemGroupOptions).mockReturnValue(new Promise(() => {}))
    await mountView()
    expect(wrapper!.find('.animate-pulse').exists()).toBe(true)
    expect(button('Iniciar contagem').attributes()).toHaveProperty('disabled')
    wrapper!.unmount()

    vi.mocked(stockCountService.listItemGroupOptions).mockRejectedValue(new Error('Network Error'))
    await mountView()
    expect(wrapper!.text()).toContain('Não foi possível carregar as opções')
    expect(button('Tentar novamente')).toBeDefined()
  })

  it('warns when the preview of the complete count says no group counts in the CMV, and turns both buttons off', async () => {
    // Stock-Count 37 · case 06
    vi.mocked(stockCountService.previewSelection).mockRejectedValue(new ApiError(422, 'COUNT_NO_CMV_GROUPS', 'x'))
    await mountView()
    await settle()

    expect(wrapper!.text()).toContain('Nenhum grupo conta no CMV')
    expect(wrapper!.get('[data-part="complete-notice"] a').attributes('href')).toBe('/estoque/grupos')
    expect(button('Iniciar contagem').attributes()).toHaveProperty('disabled')
    expect(button('Salvar rascunho').attributes()).toHaveProperty('disabled')
  })

  it('turns "Iniciar contagem" off for a selection over the limit', async () => {
    vi.mocked(stockCountService.previewSelection).mockResolvedValue({ ...SELECTION_PREVIEW, item_count: 1240, groups: [], too_large: true })
    await mountView()
    await scope('item_groups')
    await check(0)
    await settle()

    expect(wrapper!.text()).toContain('A seleção passa de 1.000 insumos. Divida em mais de uma contagem.')
    expect(button('Iniciar contagem').attributes()).toHaveProperty('disabled')
  })
})

describe('NewCountView: cards and responsibles (Stock-Count 55 §8.5)', () => {
  it('lists one card per item group of the preview, each following the count responsible', async () => {
    // case 06
    await mountView()
    await settle()

    const rows = wrapper!.findAll('[data-part="card-row"]')
    expect(rows.map((row) => row.get('[data-part="card-name"]').text())).toEqual(['Insumos Secos e Grãos', 'Bebidas do Salão', 'Carnes e Aves'])
    expect(rows[0]!.text()).toContain('18 insumos')
    expect(cardSelects()).toHaveLength(3)
    expect(cardSelects()[0]!.props('modelValue')).toBeNull()
    expect(cardSelects()[0]!.props('options')[0]).toMatchObject({ value: null, label: expect.stringContaining('Mesmo da contagem (') })
    expect(wrapper!.text()).toContain('3 grupos')
  })

  it('sends the card handed to the cook and leaves the others out', async () => {
    // case 07
    const create = vi.spyOn(stockCountService, 'createExecution').mockResolvedValue(executionDetail())
    await mountView()
    await typeName('Câmara fria')
    await settle()

    cardSelects()[1]!.vm.$emit('update:modelValue', COOK.id)
    await flushPromises()
    await clickStart()
    expect(create.mock.lastCall![0]).toMatchObject({ cards: [{ item_group_id: GROUP_B, responsible_id: COOK.id }] })
  })

  it('keeps a chosen card when the count responsible changes, and the others follow the new one', async () => {
    // case 08
    await mountView()
    await settle()
    cardSelects()[1]!.vm.$emit('update:modelValue', COOK.id)
    await flushPromises()

    countSelect().vm.$emit('update:modelValue', STOCKIST.id)
    await flushPromises()
    expect(cardSelects()[0]!.props('options')[0].label).toBe(`Mesmo da contagem (${STOCKIST.name})`)
    expect(cardSelects()[1]!.props('modelValue')).toBe(COOK.id)
  })

  it('offers the cook only on the cards, not as the responsible of the count', async () => {
    // case 09
    await mountView()
    await settle()

    const ids = (options: { value: string | null }[]) => options.map((option) => option.value)
    expect(ids(countSelect().props('options'))).not.toContain(COOK.id)
    expect(ids(cardSelects()[0]!.props('options'))).toContain(COOK.id)
    const cookLabel = cardSelects()[0]!.props('options').find((option: { value: string | null }) => option.value === COOK.id)!.label
    expect(cookLabel).toBe(`${COOK.name} (Cozinheiro)`)
  })

  it('shows "Você" without selects to the stockist, who sends no cards', async () => {
    // case 10
    const create = vi.spyOn(stockCountService, 'createExecution').mockResolvedValue(executionDetail())
    await mountView('stockist')
    await typeName('Câmara fria')
    await settle()

    expect(cardSelects()).toHaveLength(0)
    expect(wrapper!.findAll('[data-part="card-self"]').map((node) => node.text())).toEqual(['Você', 'Você', 'Você'])
    expect(wrapper!.get('[data-part="cards-note"]').text()).toBe('Você fica com todos os grupos. Só o administrador distribui os grupos.')
    await clickStart()
    expect(create.mock.lastCall![0]).toMatchObject({ responsible_id: null, modality: null })
    expect(create.mock.lastCall![0].cards).toBeUndefined()
  })

  it('explains that the cards come with the selection while there is none', async () => {
    // case 11
    await mountView()
    await scope('item_groups')

    expect(wrapper!.get('[data-part="cards-empty"]').text()).toBe('Os grupos aparecem quando você escolher o que contar.')
  })

  it('names the chosen item groups that have nothing to count', async () => {
    // case 12 (decision 198)
    vi.mocked(stockCountService.previewSelection).mockResolvedValue({ ...SELECTION_PREVIEW, groups: SELECTION_PREVIEW.groups.slice(0, 1) })
    await mountView()
    await scope('item_groups')
    await check(0)
    await check(1)
    await settle()

    expect(wrapper!.get('[data-part="notes"]').text()).toContain('Sem insumo para contar, fica de fora: Bebidas do Salão.')
  })

  it('asks the preview again when the server says the cards changed, and shows the error in the cards', async () => {
    // case 13
    vi.spyOn(stockCountService, 'createExecution').mockRejectedValue(new ApiError(422, 'SELECTION_INVALID', 'x', {}, [{ field: 'cards', message: 'x' }]))
    await mountView()
    await typeName('Câmara fria')
    await settle()
    const calls = vi.mocked(stockCountService.previewSelection).mock.calls.length

    await clickStart()
    await settle(50)
    expect(wrapper!.get('[data-part="cards-error"]').text()).toBe('Os grupos desta contagem mudaram desde a prévia. Confira os responsáveis e tente de novo.')
    expect(vi.mocked(stockCountService.previewSelection).mock.calls.length).toBeGreaterThan(calls)
  })

  it('shows the refusal of an invalid card responsible in the cards', async () => {
    // case 14
    vi.spyOn(stockCountService, 'createExecution').mockRejectedValue(new ApiError(422, 'CARD_RESPONSIBLE_INVALID', 'x'))
    await mountView()
    await typeName('Câmara fria')
    await settle()

    await clickStart()
    expect(wrapper!.get('[data-part="cards-error"]').text()).toBe('Escolha um responsável ativo para cada grupo (administrador, estoquista ou cozinheiro).')
  })
})

describe('NewCountView on a tablet (Stock-Count 13)', () => {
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

describe('NewCountView · leaving with changes (Stock-Count 66)', () => {
  const dialog = () => document.querySelector('[role="alertdialog"]')

  it('leaves an untouched form without asking', async () => {
    const router = await mountView()
    await router.push('/contagem')
    await flushPromises()

    expect(router.currentRoute.value.path).toBe('/contagem')
  })

  it('asks before leaving a changed form, and goes on once confirmed', async () => {
    const router = await mountView()
    await typeName('Câmara fria')
    await router.push('/contagem')
    await flushPromises()

    expect(router.currentRoute.value.path).toBe('/contagem/nova-tela')
    expect(dialog()!.textContent).toContain('Sair sem salvar a contagem?')
    ;[...dialog()!.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Sair')!.click()
    await flushPromises()

    expect(router.currentRoute.value.path).toBe('/contagem')
  })

  it('does not ask after the count is created', async () => {
    vi.spyOn(stockCountService, 'createExecution').mockResolvedValue(executionDetail())
    const router = await mountView()
    await typeName('Câmara fria')
    await button('Salvar rascunho').trigger('click')
    await flushPromises()

    expect(dialog()).toBeNull()
    expect(router.currentRoute.value.path).not.toBe('/contagem/nova-tela')
  })
})
