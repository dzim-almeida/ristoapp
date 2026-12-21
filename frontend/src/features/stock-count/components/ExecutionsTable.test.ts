import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { REPORT_ROUTE_NAME } from '../constants'
import { EXECUTIONS, NOW, oldRoutineExecution } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn, testRouter } from '../test-support/test-utils'
import ExecutionsTable from './ExecutionsTable.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountTable(props: Record<string, unknown> = {}, role: Role = 'admin', withLater = true) {
  signIn(role)
  const router = testRouter(withLater)
  await router.push('/contagem')
  const events: Record<string, unknown[][]> = {}
  const on = (name: string) => (...args: unknown[]) => ((events[name] ??= []).push(args))
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(ExecutionsTable, { executions: EXECUTIONS, now: NOW, ...props, onRetry: on('retry'), onClearFilters: on('clearFilters'), onAssign: on('assign'), onCancel: on('cancel') }),
        ),
    },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  await flushPromises()
  return { events }
}

const rows = () => wrapper!.findAll('tbody tr')
const part = (row: number, name: string) => rows()[row]!.find(`[data-part="${name}"]`)
// The three dots of a row: its items render in a portal, so they are read from the document
async function menuOf(row: number) {
  await rows()[row]!.get('[data-part="row-menu"]').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  const items = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
  return {
    texts: items.map((node) => node.textContent?.trim()),
    click: async (text: string) => {
      items.find((node) => node.textContent?.trim() === text)!.click()
      await flushPromises()
      // The closing menu gives the focus back to its trigger one timer later: opening another before that closes it
      await new Promise((resolve) => setTimeout(resolve))
      await flushPromises()
    },
  }
}

describe('ExecutionsTable', () => {
  it('shows each execution as the frame', async () => {
    // Stock-Count 07 · case 13
    await mountTable()

    expect(rows()).toHaveLength(6)
    // Named count in progress
    expect(part(0, 'code').text()).toBe('CT-0031')
    expect(part(0, 'title').text()).toBe('Câmara fria — sexta')
    expect(part(0, 'details').text()).toBe('15 insumos')
    expect(part(0, 'responsible').text()).toBe('Marcos Silva')
    expect(part(0, 'status').text()).toBe('Em andamento')
    expect(part(0, 'progress').text()).toBe('6 de 15 insumos')
    expect(part(0, 'date').text()).toBe('Hoje · 07:32')
    expect(part(0, 'stage').text()).toBe('Iniciada')
    // Ad hoc draft
    expect(part(1, 'title').text()).toBe('Bebidas do bar')
    expect(part(1, 'status').text()).toBe('Rascunho')
    expect(part(1, 'stage').text()).toBe('Criada')
    // Open, with a moved item
    expect(part(2, 'details').text()).toBe('42 insumos · Contagem aberta · 1 item movimentado')
    // Corrected one and the correction
    expect(part(3, 'details').text()).toBe('18 insumos · Corrigida por CT-0032')
    expect(part(5, 'title').text()).toBe('Corretiva de Vodka')
    expect(part(5, 'details').text()).toBe('3 insumos · Contagem aberta · Corrige CT-0025')
    // Cancelled day
    expect(part(4, 'status').text()).toBe('Cancelada')
    expect(part(4, 'stage').text()).toBe('Dia cancelado')
  })

  it('shows the kind of each count: "Fecha o ciclo", "Parcial · não fecha" and "Tardia de CT-NNNN" (case 01)', async () => {
    // Stock-Count 32 §16 · case 01; §10.1
    const closing = { ...EXECUTIONS[0]!, kind: 'closing' as const, closing: null }
    const partial = { ...EXECUTIONS[1]!, kind: 'regular' as const, closing: null }
    const late = { ...EXECUTIONS[2]!, kind: 'late' as const, closing: { id: '6f7a8b9c-0d1e-4f2a-8b3c-4d5e6f708192', code: 'CT-0036' } }
    await mountTable({ executions: [closing, partial, late] })
    const kinds = wrapper!.findAll('[data-part="kind"]').map((node) => node.text())
    expect(kinds.slice(0, 3)).toEqual(['Fecha o ciclo', 'Parcial · não fecha', 'Tardia de CT-0036'])
  })

  it('links each code to its screen, but not the cancelled day', async () => {
    // Stock-Count 07 · case 13
    await mountTable()

    expect(part(0, 'code').attributes('href')).toBe(`/contagem/execucoes/${EXECUTIONS[0]!.id}`)
    expect(part(2, 'code').attributes('href')).toBe(`/contagem/execucoes/${EXECUTIONS[2]!.id}/conferencia`)
    expect(part(3, 'code').attributes('href')).toBe(`/contagem/execucoes/${EXECUTIONS[3]!.id}/resultado`)
    expect(part(4, 'code').element.tagName).not.toBe('A')
  })

  it('sends the stockist to the result of a submitted count', async () => {
    await mountTable({}, 'stockist')

    expect(part(2, 'code').attributes('href')).toBe(`/contagem/execucoes/${EXECUTIONS[2]!.id}/resultado`)
  })

  it('shows plain codes before the execution screens exist', async () => {
    await mountTable({}, 'admin', false)

    expect(rows().every((row) => row.find('[data-part="code"]').element.tagName !== 'A')).toBe(true)
  })

  it('shows the filtered and error states with the executions wording', async () => {
    let { events } = await mountTable({ executions: [], hasFilters: true })
    expect(wrapper!.text()).toContain('Nenhuma contagem encontrada')
    await wrapper!.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    expect(events.clearFilters).toHaveLength(1)
    wrapper!.unmount()

    ;({ events } = await mountTable({ executions: [], error: true }))
    expect(wrapper!.text()).toContain('Não foi possível carregar as contagens')
    await wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    expect(events.retry).toHaveLength(1)
    wrapper!.unmount()

    await mountTable({ executions: [] })
    expect(wrapper!.text()).toContain('Nenhuma contagem')
  })

  it('titles a named count by its name and has no origin note', async () => {
    // Stock-Count 54 · case 07
    await mountTable()

    expect(part(0, 'title').text()).toBe('Câmara fria — sexta')
    expect(part(0, 'origin-note').exists()).toBe(false)
    expect(wrapper!.findAll('thead th').map((th) => th.text())).toContain('Contagem')
  })

  it('titles an old count by its code and says where it came from', async () => {
    // Stock-Count 54 · case 08
    await mountTable({ executions: [oldRoutineExecution()] })

    expect(part(0, 'title').text()).toBe('CT-0040')
    expect(part(0, 'origin-note').text()).toBe('Rotina Semanal')
  })

  it('tells the empty list without filters where the counts come from', async () => {
    // Stock-Count 54 · case 09
    await mountTable({ executions: [], hasFilters: false })

    expect(wrapper!.text()).toContain('As contagens criadas em "Nova contagem" aparecem aqui.')
  })
})

describe('ExecutionsTable on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('turns each execution into a card with the code, title, badge and date', async () => {
    // Stock-Count 13 · case 10
    mockScreenWidth(390)
    await mountTable()

    const cards = wrapper!.findAll('[data-part="card"]')
    expect(wrapper!.find('table').exists()).toBe(false)
    expect(cards).toHaveLength(6)
    const first = (part: string) => cards[0]!.find(`[data-part="${part}"]`)
    expect(first('code').text()).toBe('CT-0031')
    expect(first('code').element.tagName).toBe('A')
    expect(first('title').text()).toBe('Câmara fria — sexta')
    expect(first('details').text()).toBe('15 insumos')
    expect(first('status').text()).toBe('Em andamento')
    expect(first('progress').text()).toBe('6 de 15 insumos')
    expect(first('date').text()).toBe('Hoje · 07:32')
    expect(first('stage').text()).toBe('Iniciada')
  })
})

describe('ExecutionsTable on a tablet or a phone held sideways', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('drops the "Composição" column and keeps its chip under the title, so the row menu stays on the screen', async () => {
    // Responsive review 2026-12-14 · 667 px
    mockScreenWidth(667)
    await mountTable()

    const headers = wrapper!.findAll('thead th').map((th) => th.text())
    expect(headers).not.toContain('Composição')
    expect(headers).toContain('Situação')
    expect(rows()).toHaveLength(6)
    const origin = rows()[0]!.get('[data-part="title"]').element.parentElement!
    expect(origin.querySelector('[data-part="kind"]')).not.toBeNull()
    expect(rows()[0]!.findAll('[data-part="kind"]')).toHaveLength(1)
    expect(rows()[0]!.find('[data-part="row-menu"]').exists()).toBe(true)
  })

  it('tightens the cell padding below 768 px, so the five columns fit a phone held sideways', async () => {
    // Responsive review 2026-12-14: the table was 38 px wider than the screen at 667 px
    mockScreenWidth(667)
    await mountTable()
    expect(wrapper!.findAll('thead th').filter((th) => th.text() !== 'Responsável').every((th) => th.classes().includes('px-2!'))).toBe(true)
    wrapper!.unmount()
    document.body.innerHTML = ''

    mockScreenWidth(800)
    await mountTable()
    expect(wrapper!.findAll('thead th').some((th) => th.classes().includes('px-2!'))).toBe(false)
  })

  it('keeps the column on the desktop', async () => {
    // Responsive review 2026-12-14 · 1280 px
    mockScreenWidth(1280)
    await mountTable()

    expect(wrapper!.findAll('thead th').map((th) => th.text())).toContain('Composição')
    expect(rows()[0]!.findAll('[data-part="kind"]')).toHaveLength(1)
  })
})

describe('ExecutionsTable after Stock-Count 20', () => {
  it('offers the menu of a completed count to the admin, with "Estornar contagem" only before the reversal', async () => {
    // Stock-Count 20 · case 13
    const reversed = { ...EXECUTIONS[5]!, reversed_at: '2026-11-25T12:00:00Z' }
    const { events } = await mountTable({ executions: [...EXECUTIONS.slice(0, 5), reversed] })
    expect(rows()[4]!.find('[data-part="row-menu"]').exists()).toBe(false)
    expect((await menuOf(3)).texts).toEqual(['Ver resultado', 'Estornar contagem'])
    wrapper!.unmount()
    document.body.innerHTML = ''
    await mountTable({ executions: [...EXECUTIONS.slice(0, 5), reversed] })
    expect(rows()[5]!.get('[data-part="reversed"]').text()).toBe('Estornada')
    expect((await menuOf(5)).texts).toEqual(['Ver resultado', 'Contagem corretiva'])
    expect(events).toEqual({})
  })

  it('asks the view to reverse or to correct, and has no menu for the stockist', async () => {
    // Stock-Count 20 · case 13 (D4: the reversal opens in the list)
    signIn('admin')
    const router = testRouter()
    await router.push('/contagem')
    const asked: unknown[][] = []
    wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(ExecutionsTable, {
              executions: EXECUTIONS,
              now: NOW,
              onReverse: (execution: { code: string }) => asked.push(['reverse', execution.code]),
              onCorrect: (execution: { code: string }) => asked.push(['correct', execution.code]),
            }),
          ),
      },
      { attachTo: document.body, global: { plugins: [router] } },
    )
    await flushPromises()
    await (await menuOf(5)).click('Estornar contagem')
    await flushPromises()
    await (await menuOf(5)).click('Contagem corretiva')
    expect(asked).toEqual([
      ['reverse', 'CT-0026'],
      ['correct', 'CT-0026'],
    ])
    wrapper.unmount()

    await mountTable({}, 'stockist')
    expect(wrapper!.find('[data-part="row-menu"]').exists()).toBe(false)
  })
})

describe('ExecutionsTable after Stock-Count 21', () => {
  it('takes "Ver relatório" of a completed count to the report', async () => {
    // Stock-Count 21 · case 12
    signIn('admin')
    const router = testRouter()
    router.addRoute({ path: '/contagem/execucoes/:executionId/relatorio', name: REPORT_ROUTE_NAME, component: { render: () => null } })
    await router.push('/contagem')
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(ExecutionsTable, { executions: EXECUTIONS, now: NOW })) },
      { attachTo: document.body, global: { plugins: [router] } },
    )
    await flushPromises()
    await rows()[3]!.get('[data-part="row-menu"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    const items = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
    expect(items.map((node) => node.textContent?.trim())).toEqual(['Ver resultado', 'Ver relatório', 'Estornar contagem'])
    items[1]!.click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(REPORT_ROUTE_NAME)
    expect(router.currentRoute.value.params.executionId).toBe(EXECUTIONS[3]!.id)
  })

  it('opens the count from its name too, but not the cancelled day (pending item 15)', async () => {
    await mountTable()
    expect(part(0, 'title').element.tagName).toBe('A')
    expect(part(0, 'title').attributes('href')).toBe(`/contagem/execucoes/${EXECUTIONS[0]!.id}`)
    expect(part(4, 'title').element.tagName).not.toBe('A')
  })

  it('offers "Atribuir" and "Cancelar" in the menu of every open count of the admin, and the view asks the dialogs', async () => {
    const { events } = await mountTable()
    // in progress, draft and awaiting validation: both; the cancelled day: no menu
    const inProgress = await menuOf(0)
    expect(inProgress.texts).toEqual(['Atribuir contagem', 'Cancelar contagem'])
    await inProgress.click('Atribuir contagem')
    const draft = await menuOf(1)
    expect(draft.texts).toEqual(['Atribuir contagem', 'Cancelar contagem'])
    await draft.click('Cancelar contagem')
    expect((await menuOf(2)).texts).toEqual(['Atribuir contagem', 'Cancelar contagem'])
    expect(rows()[4]!.find('[data-part="row-menu"]').exists()).toBe(false)

    expect(events.assign![0]![0]).toMatchObject({ id: EXECUTIONS[0]!.id })
    expect(events.cancel![0]![0]).toMatchObject({ id: EXECUTIONS[1]!.id })
  })

  it('never offers "Atribuir" to the stockist, who only cancels the own count', async () => {
    const own = { ...EXECUTIONS[0]!, responsible: { ...EXECUTIONS[0]!.responsible, id: '99999999-9999-4999-8999-999999999999' } }
    await mountTable({ executions: [own, ...EXECUTIONS.slice(1)] }, 'stockist')
    expect((await menuOf(0)).texts).toEqual(['Cancelar contagem'])
    // Someone else's open count: nothing to offer
    expect(rows()[1]!.find('[data-part="row-menu"]').exists()).toBe(false)
  })
})
