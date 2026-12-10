import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { EVENTS, executionInProgress, NOW, RESPONSIBLES, RESULT_ITEMS, RESULT_SUMMARY } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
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

async function mountWith(component: object, props: Record<string, unknown>) {
  const router = testRouter()
  await router.push('/contagem')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(component, props)) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return router
}

describe('EventTimeline', () => {
  it('lists the five events of the frame, newest first', async () => {
    // Stock-Count 12 · case 13
    wrapper = mount(EventTimeline, { props: { events: EVENTS, origin: 'Bebidas e Bar', now: NOW } })
    const lines = wrapper.findAll('[data-part="event"]')
    expect(lines.map((line) => line.get('[data-part="event-time"]').text())).toEqual(['10:02', '09:40', '09:15', '08:05', '07:32'])
    expect(lines.map((line) => line.get('[data-part="event-title"]').text())).toEqual([
      'Contagem validada',
      'Recontagem pedida',
      // Stock-Count 20: the oldest sending is the cut of the CMV
      'Contagem enviada (corte)',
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
  const reversed = { ...completed, reversed_at: '2026-11-25T12:00:00Z', reversed_by_name: 'Carla Lima', reversal_reason: 'Validada com a compra errada.' }
  const header = async (props: Record<string, unknown>, withReport = true) => {
    const router = testRouter()
    if (withReport) router.addRoute({ path: '/contagem/execucoes/:executionId/relatorio', name: 'contagem-relatorio', component: { render: () => null } })
    await router.push('/contagem')
    return mount({ render: () => h(BaseTooltipProvider, () => h(ResultHeader, props as never)) }, { attachTo: document.body, global: { plugins: [router] } })
  }
  const buttons = (node: VueWrapper) => node.findAll('button').map((button) => button.text()).filter(Boolean)

  it('writes the message of each case', async () => {
    // Stock-Count 12 · case 18, Stock-Count 20 · case 5
    const message = async (props: Record<string, unknown>) => (await header(props)).get('[data-part="result-message"]').text()
    expect(await message({ execution: completed, isAdmin: true, isResponsible: false })).toBe('Validada por Carlos André em 24/11 às 10:02. O estoque foi baixado.')
    expect(await message({ execution: reversed, isAdmin: true, isResponsible: false })).toBe('Estornada por Carla Lima em 25/11 às 09:00.')
    const sent = executionInProgress({ status: 'awaiting_validation' })
    expect(await message({ execution: sent, isAdmin: false, isResponsible: true })).toBe(
      'Você enviou esta contagem. O administrador vai conferir e validar. Aqui você só consulta o resultado.',
    )
    expect(await message({ execution: sent, isAdmin: false, isResponsible: false })).toBe(
      'Esta contagem foi enviada. O administrador vai conferir e validar. Aqui você só consulta o resultado.',
    )
    const stockist = await header({ execution: completed, isAdmin: false, isResponsible: true })
    expect(stockist.get('[data-part="values-notice"]').text()).toBe('Só o administrador confere e valida. Você vê o resultado em modo de leitura.')
  })

  it('shows the buttons by role and by state', async () => {
    // Stock-Count 12 · case 19, Stock-Count 20 · case 5
    const admin = await header({ execution: completed, isAdmin: true, isResponsible: false })
    expect(buttons(admin)).toEqual(['Ver relatório'])
    // Stock-Count 21 · case 12: the button opens the report
    const router = admin.vm.$router
    await admin.findAll('button').find((button) => button.text() === 'Ver relatório')!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-relatorio')
    expect(admin.find('[data-part="execution-menu"]').exists()).toBe(true)

    const reversedAdmin = await header({ execution: reversed, isAdmin: true, isResponsible: false })
    expect(buttons(reversedAdmin)).toEqual(['Contagem corretiva'])
    expect(reversedAdmin.find('[data-part="execution-menu"]').exists()).toBe(false)
    expect(reversedAdmin.get('[data-part="reversed"]').text()).toBe('Estornada')

    // The report has money: admin only (Stock-Count 21 · case 12)
    const stockist = await header({ execution: completed, isAdmin: false, isResponsible: true })
    expect(buttons(stockist)).toEqual([])
    expect(stockist.find('[data-part="execution-menu"]').exists()).toBe(false)

    // Before the report route (Stock-Count 21) there is no "Ver relatório"
    expect(buttons(await header({ execution: completed, isAdmin: true, isResponsible: false }, false))).toEqual([])
  })
})
