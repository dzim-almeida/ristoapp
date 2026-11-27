import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h, ref } from 'vue'

import { parseMovementPreset } from '@/features/movements/composables/useMovementPreset'
import { BaseTooltipProvider } from '@/shared/components'

import { EVENTS, executionInProgress, NOW, RESPONSIBLES, RESULT_ITEMS, RESULT_SUMMARY } from '../fixtures'
import { testRouter } from '../test-utils'
import { adjustmentLink } from '../utils'
import AdjustStockButton from './AdjustStockButton.vue'
import CorrectedNotice from './CorrectedNotice.vue'
import CorrectionDialog from './CorrectionDialog.vue'
import EventTimeline from './EventTimeline.vue'
import ReadOnlySummaryCards from './ReadOnlySummaryCards.vue'
import ResultHeader from './ResultHeader.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountWith(component: object, props: Record<string, unknown>, withMovements = true) {
  const router = testRouter()
  if (withMovements) router.addRoute({ path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } })
  await router.push('/contagem')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(component, props)) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return router
}

describe('AdjustStockButton', () => {
  it('links a shortage and a surplus, and nothing for zero or a count not completed', async () => {
    // Stock-Count 12 · case 09
    const router = await mountWith(AdjustStockButton, { item: RESULT_ITEMS[0], code: 'CT-0031', completed: true })
    const link = wrapper!.get('[data-part="adjust-stock"]')
    expect(link.attributes('aria-label')).toBe('Ajustar estoque de Cerveja Long Neck 355 ml')
    expect(router.resolve(link.attributes('href')!).query).toEqual({
      novo: 'ajuste',
      insumo: RESULT_ITEMS[0]!.item.id,
      sentido: 'reducao',
      quantidade: '7',
      motivo: 'Contagem CT-0031',
    })
    wrapper!.unmount()

    await mountWith(AdjustStockButton, { item: RESULT_ITEMS[1], code: 'CT-0031', completed: true })
    expect(router.resolve(wrapper!.get('[data-part="adjust-stock"]').attributes('href')!).query).toMatchObject({ sentido: 'aumento', quantidade: '3' })
    wrapper!.unmount()

    await mountWith(AdjustStockButton, { item: RESULT_ITEMS[3], code: 'CT-0031', completed: true })
    expect(wrapper!.find('[data-part="adjust-stock"]').exists()).toBe(false)
    wrapper!.unmount()

    await mountWith(AdjustStockButton, { item: RESULT_ITEMS[0], code: 'CT-0031', completed: false })
    expect(wrapper!.find('[data-part="adjust-stock"]').exists()).toBe(false)
  })

  it('uses the names of the parameters of Transactions 19', () => {
    // Stock-Count 12 · case 10: the movements side reads the link as an adjustment
    const query = adjustmentLink(RESULT_ITEMS[0]!, 'CT-0031')!
    expect(Object.keys(query).sort()).toEqual(['insumo', 'motivo', 'novo', 'quantidade', 'sentido'])
    expect(parseMovementPreset(query, true)).toEqual({
      kind: 'adjustment',
      itemId: RESULT_ITEMS[0]!.item.id,
      direction: 'decrease',
      quantity: '7',
      reason: 'Contagem CT-0031',
    })
  })

  it('draws nothing, without an error, before the movements route exists', async () => {
    // Stock-Count 12 · case 11
    await mountWith(AdjustStockButton, { item: RESULT_ITEMS[0], code: 'CT-0031', completed: true }, false)
    expect(wrapper!.find('[data-part="adjust-stock"]').exists()).toBe(false)
  })

  it('explains the shortcut in its tip', async () => {
    // Stock-Count 12 · case 12
    await mountWith(AdjustStockButton, { item: RESULT_ITEMS[0], code: 'CT-0031', completed: true })
    await wrapper!.get('[data-part="adjust-stock"]').trigger('focus')
    await new Promise((resolve) => setTimeout(resolve, 800))
    await flushPromises()
    expect(document.body.textContent).toContain(
      'Ajustar estoque: um clique abre Movimentações com o insumo, a direção, a quantidade e o motivo "Contagem CT-0031" preenchidos.',
    )
  })
})

describe('EventTimeline', () => {
  it('lists the five events of the frame, newest first', async () => {
    // Stock-Count 12 · case 13
    wrapper = mount(EventTimeline, { props: { events: EVENTS, origin: 'Bebidas e Bar', now: NOW } })
    const lines = wrapper.findAll('[data-part="event"]')
    expect(lines.map((line) => line.get('[data-part="event-time"]').text())).toEqual(['10:02', '09:40', '09:15', '08:05', '07:32'])
    expect(lines.map((line) => line.get('[data-part="event-title"]').text())).toEqual([
      'Contagem validada',
      'Recontagem pedida',
      'Contagem enviada',
      'Item excluído',
      'Contagem iniciada',
    ])
    expect(lines[1]!.get('[data-part="event-detail"]').text()).toBe('Vodka Importada 1 L: "Diferença de 4 garrafas parece erro de contagem." Rodada 2.')
    expect(lines[4]!.get('[data-part="event-detail"]').text()).toBe('Bebidas e Bar, modalidade cega.')
  })

  it('folds on phones and opens with "Mostrar histórico"', async () => {
    // Stock-Count 12 · case 14
    const matchMedia = window.matchMedia
    window.matchMedia = ((query: string) => ({ matches: false, media: query, addEventListener: () => {}, removeEventListener: () => {} })) as unknown as typeof window.matchMedia
    wrapper = mount(EventTimeline, { props: { events: EVENTS, origin: 'Bebidas e Bar', now: NOW } })
    expect((wrapper.get('#timeline-list').element as HTMLElement).style.display).toBe('none')
    await wrapper.findAll('button').find((button) => button.text() === 'Mostrar histórico')!.trigger('click')
    expect((wrapper.get('#timeline-list').element as HTMLElement).style.display).toBe('')
    window.matchMedia = matchMedia
  })

  it('shows its own error with "Tentar novamente"', () => {
    // Stock-Count 12 · case 35 (the view keeps the result)
    wrapper = mount(EventTimeline, { props: { events: [], origin: '', now: NOW, error: true } })
    expect(wrapper.get('[data-part="timeline-error"]').text()).toContain('Não foi possível carregar o histórico.')
    expect(wrapper.text()).toContain('Tentar novamente')
  })
})

describe('CorrectedNotice', () => {
  it('names the correction and links to it', async () => {
    // Stock-Count 12 · case 15
    const router = await mountWith(CorrectedNotice, { correctedBy: { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', code: 'CT-0032' } })
    expect(wrapper!.text()).toContain('Esta contagem foi corrigida por CT-0032. O resultado original continua aqui, sem alteração.')
    await wrapper!.findAll('button').find((button) => button.text() === 'Ver CT-0032')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.params.executionId).toBe('6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e')
  })
})

describe('CorrectionDialog', () => {
  it('marks every item, keeps only the divergent ones, and needs one', async () => {
    // Stock-Count 12 · case 16
    const confirmed: unknown[] = []
    await mountWith(CorrectionDialog, {
      open: true,
      code: 'CT-0031',
      items: RESULT_ITEMS,
      responsibles: RESPONSIBLES,
      selfId: RESPONSIBLES[2]!.id,
      onConfirm: (values: unknown) => confirmed.push(values),
    })
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!
    const button = (text: string) => [...dialog.querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)!
    expect(dialog.textContent).toContain('Uma nova contagem avulsa, ligada a CT-0031, com os itens abaixo. O resultado original não muda.')
    expect(dialog.querySelector('[data-part="chosen-count"]')!.textContent).toBe('5 de 5 itens')

    button('Marcar com divergência').click()
    await flushPromises()
    expect(dialog.querySelector('[data-part="chosen-count"]')!.textContent).toBe('4 de 5 itens')
    button('Criar contagem corretiva').click()
    expect(confirmed).toEqual([
      { itemIds: [RESULT_ITEMS[0]!.id, RESULT_ITEMS[1]!.id, RESULT_ITEMS[2]!.id, RESULT_ITEMS[4]!.id], responsibleId: RESPONSIBLES[2]!.id, modality: 'blind', instructions: '' },
    ])

    for (const box of dialog.querySelectorAll<HTMLInputElement>('[data-part="correction-item"] input')) {
      if (box.checked) box.click()
    }
    await flushPromises()
    expect(button('Criar contagem corretiva').disabled).toBe(true)
  })
})

describe('CorrectionDialog loading', () => {
  it('marks the items that arrive after the dialog opens', async () => {
    const items = ref<typeof RESULT_ITEMS>([])
    const router = testRouter()
    await router.push('/contagem')
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(CorrectionDialog, { open: true, code: 'CT-0031', items: items.value, responsibles: RESPONSIBLES, selfId: RESPONSIBLES[2]!.id })) },
      { attachTo: document.body, global: { plugins: [router] } },
    )
    await flushPromises()
    items.value = RESULT_ITEMS
    await flushPromises()
    expect(document.querySelector('[data-part="chosen-count"]')!.textContent).toBe('5 de 5 itens')
  })
})

describe('ReadOnlySummaryCards', () => {
  it('shows the four cards of the stockist, without R$', () => {
    // Stock-Count 12 · case 17
    const { shortage_value: _a, surplus_value: _b, net_value: _c, items_without_cost: _d, ...read } = RESULT_SUMMARY
    const cards = mount(ReadOnlySummaryCards, { props: { summary: read } })
    expect(cards.get('[data-part="summary-accuracy"]').text()).toBe('Acuracidade86%, acuracidade crítica12 de 14 itens sem divergência')
    // Stock-Count 14 · case 6
    expect(cards.get('[data-part="accuracy-value"]').attributes('data-band')).toBe('critical')
    expect(cards.get('[data-part="summary-divergent"]').text()).toBe('Com divergência43 faltas e 1 sobra')
    expect(cards.get('[data-part="summary-counted"]').text()).toBe('Contados14de 15 itens')
    expect(cards.get('[data-part="summary-excluded"]').text()).toBe('Excluídos1pelo administrador')
    expect(cards.text()).not.toContain('R$')
  })
})

describe('ResultHeader', () => {
  const completed = executionInProgress({
    status: 'completed',
    validated_at: '2026-11-24T13:02:00Z',
    validated_by_name: 'Carlos André',
  })

  it('writes the message of each case', () => {
    // Stock-Count 12 · case 18
    const message = (props: Record<string, unknown>) => mount(ResultHeader, { props: props as never }).get('[data-part="result-message"]').text()
    expect(message({ execution: completed, isAdmin: true, isResponsible: false })).toBe('Validada por Carlos André em 24/11 às 10:02. Esta contagem não muda mais.')
    const sent = executionInProgress({ status: 'awaiting_validation' })
    expect(message({ execution: sent, isAdmin: false, isResponsible: true })).toBe(
      'Você enviou esta contagem. O administrador vai conferir e validar. Aqui você só consulta o resultado.',
    )
    expect(message({ execution: sent, isAdmin: false, isResponsible: false })).toBe(
      'Esta contagem foi enviada. O administrador vai conferir e validar. Aqui você só consulta o resultado.',
    )
    const stockist = mount(ResultHeader, { props: { execution: completed, isAdmin: false, isResponsible: true } })
    expect(stockist.get('[data-part="result-message"]').text()).toContain('Validada por Carlos André')
    expect(stockist.get('[data-part="values-notice"]').text()).toBe('Valores em R$ e custos aparecem só para o administrador.')
  })

  it('offers "Contagem corretiva" to the admin of a completed count not corrected yet', () => {
    // Stock-Count 12 · case 19
    const hasButton = (props: Record<string, unknown>) => mount(ResultHeader, { props: props as never }).text().includes('Contagem corretiva')
    expect(hasButton({ execution: completed, isAdmin: true, isResponsible: false })).toBe(true)
    expect(hasButton({ execution: { ...completed, corrected_by: { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', code: 'CT-0032' } }, isAdmin: true, isResponsible: false })).toBe(false)
    expect(hasButton({ execution: completed, isAdmin: false, isResponsible: true })).toBe(false)
  })
})
