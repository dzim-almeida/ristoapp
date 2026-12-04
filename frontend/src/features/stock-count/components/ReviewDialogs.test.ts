import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { DAVI, executionInProgress, MARCOS, RESPONSIBLES, RESULT_ITEMS, ROUNDS } from '../fixtures'
import { stockCountService } from '../service'
import { testRouter } from '../test-utils'
import ExcludeItemDialog from './ExcludeItemDialog.vue'
import RecountDialog from './RecountDialog.vue'
import RoundsDrawer from './RoundsDrawer.vue'

let wrapper: VueWrapper | undefined
let events: unknown[][] = []

beforeEach(() => {
  setActivePinia(createPinia())
  events = []
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function open(component: object, props: Record<string, unknown>, withRouter = false) {
  const router = testRouter()
  router.addRoute({ path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } })
  await router.push('/contagem')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(component, { open: true, ...props })) },
    { attachTo: document.body, global: { plugins: [...(withRouter ? [router] : [router]), [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  await flushPromises()
  return router
}
const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const button = (text: string) => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)!
async function type(text: string) {
  const textarea = dialog().querySelector<HTMLTextAreaElement>('textarea')!
  textarea.value = text
  textarea.dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('ExcludeItemDialog', () => {
  it('needs the reason and confirms it', async () => {
    // Stock-Count 11 · case 20 (the version is read by useExcludeItem, case 24)
    await open(ExcludeItemDialog, { item: RESULT_ITEMS[0], onConfirm: (reason: string) => events.push([reason]) })
    expect(dialog().textContent).toContain('Cerveja Long Neck 355 ml · BEB-001 · Bebidas')
    await type('Quebrou')
    expect(button('Excluir item').disabled).toBe(true)
    await type('Garrafa quebrada no transporte')
    button('Excluir item').click()
    expect(events).toEqual([['Garrafa quebrada no transporte']])
  })
})

describe('RecountDialog', () => {
  it('keeps the responsible without sending one, or sends the one chosen', async () => {
    // Stock-Count 11 · case 21
    await open(RecountDialog, {
      item: RESULT_ITEMS[0],
      current: MARCOS,
      responsibles: RESPONSIBLES,
      onConfirm: (...args: unknown[]) => events.push(args),
    })
    expect(dialog().textContent).toContain('Cerveja Long Neck 355 ml · Rodada 1 → 2')
    const select = wrapper!.getComponent(BaseSelect)
    expect(select.props('options')[0]).toEqual({ value: MARCOS.id, label: 'Marcos Silva (atual)' })

    await type('Diferença grande demais')
    button('Pedir recontagem').click()
    select.vm.$emit('update:modelValue', DAVI.id)
    await flushPromises()
    button('Pedir recontagem').click()
    expect(events).toEqual([
      ['Diferença grande demais', null, 'Marcos Silva'],
      ['Diferença grande demais', DAVI.id, 'Davi Santos'],
    ])
  })
})

describe('RoundsDrawer', () => {
  it('lists the rounds from the newest, with their situation and the reason of the recount', async () => {
    // Stock-Count 11 · case 23
    vi.spyOn(stockCountService, 'getItemRounds').mockResolvedValue([...ROUNDS].reverse())
    await open(RoundsDrawer, { executionId: executionInProgress().id, item: RESULT_ITEMS[0] })

    const rounds = [...document.querySelectorAll('[data-part="round"]')]
    expect(rounds.map((round) => round.querySelector('h3')!.textContent)).toEqual(['Rodada 2', 'Rodada 1'])
    expect(rounds[0]!.textContent).toContain('Em vigor')
    expect(rounds[1]!.textContent).toContain('Substituída')
    expect(rounds[0]!.querySelector('[data-part="round-origin"]')!.textContent?.trim()).toBe(
      'Recontagem pedida por Carla Lima: "Diferença grande demais para a semana."',
    )
    expect(rounds[1]!.querySelector('[data-part="round-origin"]')!.textContent?.trim()).toBe('Contagem inicial')
  })

  it('shows each part with the unit label of the screen ("L", not "l")', async () => {
    // Verification V7 (2026-11-26): the drawer showed "12 l" while the rest of the screen shows "12 L"
    const litres = { ...ROUNDS[1]!.measurements[1]!, quantity: '12.000', unit: 'l' as const }
    vi.spyOn(stockCountService, 'getItemRounds').mockResolvedValue([{ ...ROUNDS[1]!, measurements: [litres] }])
    await open(RoundsDrawer, { executionId: executionInProgress().id, item: RESULT_ITEMS[0] })

    const part = document.querySelector('[data-part="round-part"]')!
    expect(part.textContent?.trim()).toBe('12 L')
  })
})
