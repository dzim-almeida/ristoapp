import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import type { Role } from '@/features/auth/types'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { DAVI, execution, NOW, RESPONSIBLES } from '../test-support/fixtures'
import { HISTORY_DEFAULTS } from '../schemas/filters.schema'
import { mockScreenWidth } from '../test-support/test-screen'
import { signIn, testRouter } from '../test-support/test-utils'
import RoutineHistoryTable from './RoutineHistoryTable.vue'

const ROWS = [
  execution({
    id: 'c6d7e8f9-a0b1-4c2d-8e3f-4a5b6c7d8e9f',
    code: 'CT-0027',
    status: 'completed',
    scheduled_for: '2026-11-17',
    progress: { total: 15, counted: 15, pending: 0, excluded: 0 },
    submitted_at: '2026-11-17T17:00:00Z',
    validated_at: '2026-11-17T18:30:00Z',
    accuracy: '93.00',
  }),
  execution({
    id: 'd7e8f9a0-b1c2-4d3e-8f4a-5b6c7d8e9fa0',
    code: 'CT-0019',
    status: 'cancelled',
    day_cancelled: true,
    scheduled_for: '2026-11-03',
    responsible: DAVI,
    cancelled_at: '2026-11-03T15:00:00Z',
  }),
  execution({
    id: 'e8f9a0b1-c2d3-4e4f-8a5b-6c7d8e9fa0b1',
    code: 'CT-0015',
    status: 'completed',
    scheduled_for: '2026-10-27',
    progress: { total: 15, counted: 14, pending: 0, excluded: 1 },
    validated_at: '2026-10-27T18:45:00Z',
    accuracy: '86.40',
  }),
]

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountTable(role: Role) {
  signIn(role)
  const router = testRouter()
  await router.push('/contagem')
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(RoutineHistoryTable, { executions: ROWS, now: NOW, filters: HISTORY_DEFAULTS, responsibles: role === 'admin' ? RESPONSIBLES : [] }),
        ),
    },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  await flushPromises()
  return { router }
}

const rows = () => wrapper!.findAll('tbody tr')
const headers = () => wrapper!.findAll('thead th').map((th) => th.text())

describe('RoutineHistoryTable', () => {
  it('shows the rows of the frame, with the accuracy and the actions without a header', async () => {
    // Stock-Count 09 · case 20
    await mountTable('admin')

    expect(headers()).toEqual(['Código', 'Data', 'Responsável', 'Situação', 'Itens', 'Acurácia', 'Ações'])
    expect(wrapper!.findAll('thead th').at(-1)!.find('.sr-only').exists()).toBe(true)
    const [done, cancelledDay, excluded] = rows()
    expect(done!.get('[data-part="date"]').text()).toBe('Ter 17/11')
    expect(done!.get('[data-part="stage"]').text()).toBe('Concluída às 15:30')
    expect(done!.get('[data-part="items"]').text()).toBe('15 de 15')
    expect(done!.get('[data-part="accuracy"]').text()).toBe('93%, acuracidade baixa')
    // Stock-Count 14 · case 7: from 90 to 95, the light red
    expect(done!.get('[data-part="accuracy-value"]').classes()).toContain('text-danger')
    expect(done!.find('[data-part="open"]').exists()).toBe(true)
    expect(cancelledDay!.get('[data-part="stage"]').text()).toBe('Dia cancelado')
    expect(cancelledDay!.get('[data-part="items"]').text()).toBe('—')
    expect(cancelledDay!.get('[data-part="accuracy"]').text()).toBe('—')
    expect(excluded!.get('[data-part="items"]').text()).toBe('14 de 15 · 1 excluído')
    expect(excluded!.get('[data-part="accuracy"]').text()).toBe('86,4%, acuracidade crítica')
  })

  it('leaves the accuracy and the responsible filter out for the stockist', async () => {
    // Stock-Count 09 · case 21
    await mountTable('stockist')

    expect(headers()).not.toContain('Acurácia')
    expect(wrapper!.findAllComponents(BaseSelect).map((select) => select.props('label'))).toEqual([
      'Filtrar por período',
      'Filtrar por situação',
    ])
  })

  it('opens the destination of the row; a cancelled day has no action', async () => {
    // Stock-Count 09 · case 42
    const { router } = await mountTable('admin')

    expect(rows()[1]!.find('[data-part="open"]').exists()).toBe(false)
    await rows()[0]!.get('[data-part="open"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe(`/contagem/execucoes/${ROWS[0]!.id}/resultado`)
  })
})

describe('RoutineHistoryTable on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())
  const cards = () => wrapper!.findAll('[data-part="card"]')

  it('turns the history into cards with the code, responsible, items, accuracy and the open button', async () => {
    // Stock-Count 13 · case 12
    mockScreenWidth(390)
    await mountTable('admin')

    expect(wrapper!.find('table').exists()).toBe(false)
    const [done, cancelledDay] = cards()
    expect(done!.get('[data-part="date"]').text()).toBe('Ter 17/11')
    expect(done!.get('[data-part="stage"]').text()).toBe('Concluída às 15:30')
    expect(done!.get('[data-part="responsible"]').text()).not.toBe('')
    expect(done!.get('[data-part="items"]').text()).toBe('15 de 15')
    expect(done!.get('[data-part="accuracy"]').text()).toBe('93%, acuracidade baixa')
    // Stock-Count 14 · case 7: from 90 to 95, the light red
    expect(done!.get('[data-part="accuracy-value"]').classes()).toContain('text-danger')
    expect(done!.find('[data-part="open"]').exists()).toBe(true)
    expect(cancelledDay!.find('[data-part="open"]').exists()).toBe(false)
  })

  it('leaves the accuracy out of the cards of the stockist', async () => {
    // Stock-Count 13 · case 12
    mockScreenWidth(390)
    await mountTable('stockist')

    expect(cards().length).toBeGreaterThan(0)
    expect(wrapper!.find('[data-part="accuracy"]').exists()).toBe(false)
  })
})
