import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { NOW, ROUTINES } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn, testRouter } from '../test-support/test-utils'
import RoutinesTable from './RoutinesTable.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountTable(props: Record<string, unknown>, role: Role = 'admin', withLater = true) {
  signIn(role)
  const router = testRouter(withLater)
  await router.push('/contagem')
  const events: Record<string, unknown[]> = {}
  const on = (name: string) => (...args: unknown[]) => ((events[name] ??= []).push(args))
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(RoutinesTable, {
            routines: ROUTINES,
            now: NOW,
            ...props,
            onRetry: on('retry'),
            onClearFilters: on('clearFilters'),
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  await flushPromises()
  return { events }
}

const rows = () => wrapper!.findAll('tbody tr')
const cell = (row: number, part: string) => rows()[row]!.find(`[data-part="${part}"]`)

describe('RoutinesTable', () => {
  it('shows each routine as the frame', async () => {
    // Stock-Count 07 · case 11
    await mountTable({})

    expect(rows()).toHaveLength(5)
    expect(cell(0, 'name').text()).toBe('Estoque Semanal Geral')
    expect(cell(0, 'items').text()).toBe('18 insumos')
    expect(cell(0, 'scope').text()).toBe('2 grupos · 18 insumos')
    expect(cell(0, 'frequency').text()).toBe('Semanal')
    expect(cell(0, 'schedule').text()).toBe('Ter · 08:30')
    expect(cell(0, 'responsible').text()).toBe('Marcos Silva')
    expect(cell(0, 'status').text()).toBe('Programada')
    expect(cell(0, 'occurrence').text()).toBe('Hoje · 08:30')
    expect(cell(2, 'status').text()).toBe('Em andamento')
    expect(cell(2, 'open-code').text()).toBe('CT-0031')
    expect(cell(3, 'open-code').text()).toBe('CT-0029')
    expect(cell(4, 'occurrence').text()).toBe('—')
  })

  it('shows "O que conta" with the badge of all items or of the groups', async () => {
    // Stock-Count 26 · case 08
    await mountTable({ routines: [ROUTINES[0]!, { ...ROUTINES[1]!, all_items: true, groups: [], unique_item_count: 148 }] })

    expect(wrapper!.findAll('th').map((th) => th.text())).toContain('O que conta')
    const groups = cell(0, 'scope')
    expect(groups.text()).toBe('2 grupos · 18 insumos')
    expect(groups.attributes('title')).toBe('Insumos Secos, Grãos')
    expect(groups.classes().join(' ')).not.toContain('success')
    const all = cell(1, 'scope')
    expect(all.text()).toBe('Todos os insumos · 148')
    expect(all.attributes('title')).toBeUndefined()
    expect(all.classes().join(' ')).toContain('success')
  })

  it('keeps an overdue routine scheduled and writes the delay in red', async () => {
    // Stock-Count 07 · case 11
    await mountTable({})

    expect(cell(1, 'status').text()).toBe('Programada')
    expect(cell(1, 'occurrence').text()).toBe('Qua 18/11')
    expect(cell(1, 'overdue').text()).toBe('Atrasada · +2 não realizadas')
    expect(cell(1, 'overdue').classes()).toContain('text-danger')
  })

  it('links the name to the routine once its screen exists', async () => {
    await mountTable({})
    expect(cell(0, 'name').element.tagName).toBe('A')
    expect(cell(0, 'name').attributes('href')).toBe(`/contagem/rotinas/${ROUTINES[0]!.id}`)

    wrapper!.unmount()
    await mountTable({}, 'admin', false)
    expect(cell(0, 'name').element.tagName).not.toBe('A')
  })

  it('has the menu column only for the admin', async () => {
    await mountTable({})
    expect(wrapper!.findAll('thead th').map((th) => th.text())).toContain('Ações')

    wrapper!.unmount()
    await mountTable({}, 'stockist')
    expect(wrapper!.findAll('thead th').map((th) => th.text())).not.toContain('Ações')
  })

  it('shows the empty, filtered and error states of frame 9', async () => {
    // Stock-Count 07 · case 12
    let { events } = await mountTable({ routines: [] })
    expect(wrapper!.text()).toContain('Nenhuma rotina cadastrada')
    expect(wrapper!.text()).toContain('Crie a primeira rotina para programar as contagens de estoque do restaurante.')
    const buttons = () => wrapper!.findAll('[data-part="empty-actions"] button').map((button) => button.text())
    expect(buttons()).toEqual(['Nova contagem', 'Nova rotina'])
    wrapper!.unmount()

    await mountTable({ routines: [] }, 'stockist')
    expect(wrapper!.text()).toContain('Nenhuma rotina cadastrada')
    expect(wrapper!.find('[data-part="empty-actions"]').exists()).toBe(false)
    wrapper!.unmount()

    ;({ events } = await mountTable({ routines: [], hasFilters: true }))
    expect(wrapper!.text()).toContain('Nenhuma rotina encontrada')
    expect(wrapper!.text()).toContain('Nenhum resultado para os filtros aplicados. Ajuste a busca ou limpe os filtros.')
    await wrapper!.findAll('button').find((button) => button.text() === 'Limpar filtros')!.trigger('click')
    expect(events.clearFilters).toHaveLength(1)
    wrapper!.unmount()

    ;({ events } = await mountTable({ routines: [], error: true }))
    expect(wrapper!.text()).toContain('Não foi possível carregar as rotinas')
    expect(wrapper!.text()).toContain('Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador.')
    await wrapper!.findAll('button').find((button) => button.text() === 'Tentar novamente')!.trigger('click')
    expect(events.retry).toHaveLength(1)
  })
})

describe('RoutinesTable on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())
  const cards = () => wrapper!.findAll('[data-part="card"]')
  const inCard = (index: number, part: string) => cards()[index]!.find(`[data-part="${part}"]`)

  it('turns each routine into a card with the name, badge and date', async () => {
    // Stock-Count 13 · case 9
    mockScreenWidth(390)
    await mountTable({})

    expect(wrapper!.find('table').exists()).toBe(false)
    expect(cards()).toHaveLength(5)
    expect(inCard(0, 'name').text()).toBe('Estoque Semanal Geral')
    expect(inCard(0, 'name').attributes('href')).toBe(`/contagem/rotinas/${ROUTINES[0]!.id}`)
    // The line of "O que conta" in the place of the items (Stock-Count 26 §6.3)
    expect(inCard(0, 'scope').text()).toBe('2 grupos · 18 insumos')
    expect(inCard(2, 'open-code').text()).toBe('CT-0031')
    expect(inCard(1, 'overdue').text()).toBe('Atrasada · +2 não realizadas')
    expect(inCard(1, 'overdue').classes()).toContain('text-danger')
    expect(cards()[0]!.find(`button[aria-label="Ações da rotina ${ROUTINES[0]!.name}"]`).exists()).toBe(true)
  })

  it('has no menu on the cards of the stockist', async () => {
    // Stock-Count 13 · case 9
    mockScreenWidth(390)
    await mountTable({}, 'stockist')

    expect(cards()).toHaveLength(5)
    expect(wrapper!.find('button[aria-label^="Ações da rotina"]').exists()).toBe(false)
  })
})
