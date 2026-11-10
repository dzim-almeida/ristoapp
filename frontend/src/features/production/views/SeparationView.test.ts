import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseQrScanner, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'

import { LOT, LOT_ID, LOT_LABELS, page, PRODUCTION_TEST_ROUTES, SEPARATIONS, SEPARATIONS_SUMMARY } from '../fixtures'
import { productionService } from '../service'
import type { Lot, SeparationResult } from '../types'
import SeparationView from './SeparationView.vue'

let wrapper: VueWrapper | undefined
let router: Router

async function mountView(role: Role = 'admin', path = '/producao/separacao') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Ana Souza', email: 'ana@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Restaurante Bella Massa', role },
  })
  router = createRouter({
    history: createMemoryHistory(),
    routes: PRODUCTION_TEST_ROUTES.map(([routePath, name]) => ({ path: routePath, name, component: { render: () => null } })),
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(SeparationView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const bodyButton = (text: string) =>
  [...document.body.querySelectorAll<HTMLButtonElement>('button')].find((candidate) => candidate.textContent?.trim() === text)
async function click(text: string) {
  const target = bodyButton(text)
  expect(target, `button "${text}"`).toBeDefined()
  target!.click()
  await flushPromises()
}
const dialog = () => document.body.querySelector<HTMLElement>('[role="dialog"]')!
async function dialogClick(text: string) {
  const target = [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((candidate) => candidate.textContent?.trim() === text)
  expect(target, `dialog button "${text}"`).toBeDefined()
  target!.click()
  await flushPromises()
}
const groups = () => wrapper!.findAll('[data-part="separation-group"]')

async function typeDecimal(input: HTMLInputElement, value: string) {
  input.dispatchEvent(new Event('focus'))
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

function separatedLot(fields: Partial<Lot> = {}): Lot {
  return {
    ...LOT,
    portions: LOT.portions.map((portion) => (portion.number <= 2 ? { ...portion, status: 'separated' as const } : portion)),
    ...fields,
  }
}

function result(lot: Lot | null): SeparationResult {
  return { separation_ids: ['11111111-1111-4111-8111-111111111111'], lot, item_separated_quantity: '2.000' }
}

async function openSeparate() {
  await click('Separar insumo')
}
const scanner = () => wrapper!.findComponent(BaseQrScanner)
async function chooseTab(label: 'Ler QR Code' | 'Digitar código' | 'Sem lote') {
  const value = { 'Ler QR Code': 'qr', 'Digitar código': 'code', 'Sem lote': 'unlotted' }[label]
  wrapper!.findAllComponents(BaseSegmentedControl).find((control) => control.props('legend') === 'Como separar')!.vm.$emit('update:modelValue', value)
  await flushPromises()
}

/** Types the number of the lot, leaving the prefix as it starts, and clicks "Buscar". */
async function searchCode(number: string) {
  const field = [...dialog().querySelectorAll<HTMLInputElement>('input')][1]!
  field.value = number
  field.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
  await click('Buscar')
}

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-11-04T12:00:00Z'))
  vi.spyOn(productionService, 'listSeparations').mockResolvedValue(page(SEPARATIONS))
  vi.spyOn(productionService, 'getSeparationsSummary').mockResolvedValue(SEPARATIONS_SUMMARY)
  vi.spyOn(productionService, 'searchUnlottedItems').mockResolvedValue([])
  vi.stubGlobal('print', vi.fn())
})

afterEach(() => {
  window.dispatchEvent(new Event('afterprint'))
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('SeparationView page', () => {
  it('groups by item with the coverage of the pending orders', async () => {
    // case 1
    await mountView()

    expect(groups()).toHaveLength(4)
    expect(groups()[0]!.get('[data-part="coverage"]').text()).toContain('Faltam 2 L')
    expect(groups()[0]!.get('[data-part="coverage"]').text()).toContain('OP-2026-091 OP-2026-093')
    expect(groups()[1]!.get('[data-part="coverage"]').text()).toContain('Coberto')
    expect(groups()[2]!.get('[data-part="coverage"]').text()).toContain('Sem OP pendente')
  })

  it('marks "Use primeiro" and shows "Sem lote" with an unknown expiry', async () => {
    // case 2
    await mountView()

    const molho = groups()[1]!.findAll('[data-part="separation-entry"]')
    expect(molho[0]!.find('[data-part="use-first"]').exists()).toBe(true)
    expect(molho[1]!.find('[data-part="use-first"]').exists()).toBe(false)
    expect(groups()[3]!.text()).toContain('Validade desconhecida')
    expect(groups()[3]!.text()).toContain('Sem lote')
  })

  it('offers "Registrar perda" on the expired entry, never "Devolver"', async () => {
    // case 3
    await mountView()

    const creme = groups()[2]!
    expect(creme.findAll('button').map((button) => button.text())).toEqual(['Registrar perda'])
    expect(groups()[1]!.findAll('button').map((button) => button.text())).toEqual(['Devolver', 'Devolver'])
  })

  it('shows the cards and the alert of the expired separated', async () => {
    // case 4
    await mountView()

    expect(wrapper!.findAll('[data-part="separation-summary"] > li').map((card) => card.text())).toEqual([
      'Insumos separados4',
      'Faltam para as OPs pendentes1',
      'Vencidos na separação1',
    ])
    expect(wrapper!.get('[data-part="expired-alert"]').text()).toContain('1 item separado venceu')
  })

  it('registers the loss of the expired separated', async () => {
    // case 18
    const loss = vi.spyOn(productionService, 'registerExpiredLoss').mockResolvedValue({ ...LOT, status: 'expired' })
    await mountView()

    await groups()[2]!.get('button').trigger('click')
    await flushPromises()
    const confirm = document.querySelector('[role="alertdialog"]')!
    expect(confirm.textContent).toContain('Lançar perda de 1 kg do Creme de Confeiteiro (OP-2026-085) com o motivo "Validade vencida"?')
    ;[...confirm.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Registrar perda')!.click()
    await flushPromises()

    expect(loss).toHaveBeenCalledWith('7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e85')
    expect(wrapper!.text()).toContain('Perda registrada')
  })
})

describe('SeparateDialog by QR', () => {
  it('separates each read with a portion at once and lists it', async () => {
    // case 5
    const separate = vi.spyOn(productionService, 'separate').mockResolvedValue(result(separatedLot()))
    await mountView()
    await openSeparate()

    scanner().vm.$emit('decode', `https://app.ristoapp.com.br/l/${LOT_ID}?p=2&q=2L`)
    await flushPromises()

    expect(separate).toHaveBeenCalledTimes(1)
    expect(separate).toHaveBeenCalledWith({ lot_id: LOT_ID, portion_numbers: [2] })
    const read = dialog().querySelector('[data-part="qr-read"]')!
    expect(read.textContent).toContain('Molho de Tomate Base')
    expect(read.textContent).toContain('Porção 2 de 4 · 2 L')
    expect(bodyButton('Concluir · 1 porção separada')).toBeDefined()
  })

  it('lists a refused read with the reason', async () => {
    // case 6
    const message = 'Esta porção já foi separada.'
    vi.spyOn(productionService, 'separate').mockRejectedValue(new ApiError(409, 'PORTION_ALREADY_SEPARATED', message))
    await mountView()
    await openSeparate()

    scanner().vm.$emit('decode', `https://app.ristoapp.com.br/l/${LOT_ID}?p=3&q=2L`)
    await flushPromises()

    expect(dialog().querySelector('[data-part="qr-read"]')!.textContent).toContain(message)
    expect(bodyButton('Concluir')).toBeDefined()
  })

  it('gives the portion back with "Desfazer"', async () => {
    // case 7
    vi.spyOn(productionService, 'separate').mockResolvedValue(result(separatedLot()))
    const back = vi.spyOn(productionService, 'returnSeparated').mockResolvedValue({ lot: LOT, leftovers: [] })
    await mountView()
    await openSeparate()
    scanner().vm.$emit('decode', `https://app.ristoapp.com.br/l/${LOT_ID}?p=2&q=2L`)
    await flushPromises()

    await click('Desfazer')

    expect(back).toHaveBeenCalledWith({ lot_id: LOT_ID, portions: [{ portion_id: LOT.portions[1]!.id, outcome: 'intact' }] })
    expect(dialog().querySelector('[data-part="qr-read"]')).toBeNull()
  })

  it('opens the code tab with the lot of a QR without portion', async () => {
    // case 8
    const getLot = vi.spyOn(productionService, 'getLot').mockResolvedValue(LOT)
    await mountView()
    await openSeparate()

    scanner().vm.$emit('decode', `https://app.ristoapp.com.br/l/${LOT_ID}`)
    await flushPromises()

    expect(getLot).toHaveBeenCalledWith(LOT_ID)
    expect(dialog().querySelector('[data-part="lot-card"]')!.textContent).toContain('OP-2026-084')
  })
})

describe('SeparateDialog by code', () => {
  it('starts on the year prefix, searches on Enter and tells a lot not found', async () => {
    // case 9
    const byCode = vi.spyOn(productionService, 'getLotByCode').mockRejectedValue(new ApiError(404, 'LOT_NOT_FOUND', 'Lote não encontrado.'))
    await mountView()
    await openSeparate()
    await chooseTab('Digitar código')

    const [prefix, number] = [...dialog().querySelectorAll<HTMLInputElement>('input')]
    expect(prefix!.value).toBe('OP-2026-')
    number!.value = '999'
    number!.dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()
    number!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
    await flushPromises()

    expect(byCode).toHaveBeenCalledWith('OP-2026-999')
    expect(dialog().textContent).toContain('Lote não encontrado.')
  })

  it('disables the portions that cannot be separated, with the reason', async () => {
    // case 10
    const lot: Lot = {
      ...LOT,
      portions: LOT.portions.map((portion) =>
        portion.number === 1 ? { ...portion, status: 'used' as const } : portion.number === 4 ? { ...portion, status: 'separated' as const } : portion,
      ),
    }
    vi.spyOn(productionService, 'getLotByCode').mockResolvedValue(lot)
    await mountView()
    await openSeparate()
    await chooseTab('Digitar código')
    await searchCode('084')

    const chips = [...dialog().querySelectorAll<HTMLElement>('[data-part="portion-chip"]')]
    expect(chips[0]!.getAttribute('aria-disabled')).toBe('true')
    expect(chips[0]!.getAttribute('aria-label')).toBe('Porção 1: Usada')
    expect(chips[3]!.getAttribute('aria-label')).toBe('Porção 4: Já separada')
    expect(chips[1]!.getAttribute('aria-disabled')).toBeNull()
  })

  it('offers the shortcuts that fit and separates the chosen portions', async () => {
    // case 11
    vi.spyOn(productionService, 'getLotByCode').mockResolvedValue(LOT)
    const separate = vi.spyOn(productionService, 'separate').mockResolvedValue(result(separatedLot()))
    await mountView()
    await openSeparate()
    await chooseTab('Digitar código')
    await searchCode('084')

    expect(bodyButton('2 porções')).toBeDefined()
    expect(bodyButton('Todas · 5')).toBeDefined()
    expect(bodyButton('10 porções')).toBeUndefined()
    await click('2 porções')
    expect(dialog().querySelector('[data-part="separate-summary"]')!.textContent).toContain('Separar 2 porções')
    await click('Separar 2 porções')

    expect(separate).toHaveBeenCalledWith({ lot_id: LOT_ID, portion_numbers: [1, 2] })
    expect(wrapper!.text()).toContain('Separado do lote OP-2026-084')
  })

  it('reloads the lot after a refusal, keeping the reason and the portions still stored', async () => {
    // Final verification V5: someone else separated portion 1 while the dialog was open
    const message = 'Porção 1 de 5 já separada por Estela Estoquista.'
    vi.spyOn(productionService, 'getLotByCode').mockResolvedValue(LOT)
    const byId = vi
      .spyOn(productionService, 'getLot')
      .mockResolvedValue({ ...LOT, portions: LOT.portions.map((portion) => (portion.number === 1 ? { ...portion, status: 'separated' as const } : portion)) })
    vi.spyOn(productionService, 'separate').mockRejectedValue(new ApiError(409, 'PORTION_ALREADY_SEPARATED', message))
    await mountView()
    await openSeparate()
    await chooseTab('Digitar código')
    await searchCode('084')
    await click('2 porções')
    const listsBefore = vi.mocked(productionService.listSeparations).mock.calls.length
    await click('Separar 2 porções')

    expect(byId).toHaveBeenCalledWith(LOT_ID)
    // The page behind (and the orders) reload too: the refusal means the stock changed
    expect(vi.mocked(productionService.listSeparations).mock.calls.length).toBeGreaterThan(listsBefore)
    expect(dialog().querySelector('[data-part="lot-error"]')!.textContent).toContain(message)
    const chips = [...dialog().querySelectorAll<HTMLElement>('[data-part="portion-chip"]')]
    expect(chips[0]!.getAttribute('aria-label')).toBe('Porção 1: Já separada')
    expect(bodyButton('Separar 1 porção')).toBeDefined()
  })

  it('offers quantities and "Tudo" on a whole lot', async () => {
    // case 11
    const whole: Lot = { ...LOT, portioning: 'whole', portion_count: null, portion_quantity: null, remainder_quantity: null, stored_quantity: '7.500' }
    vi.spyOn(productionService, 'getLotByCode').mockResolvedValue(whole)
    await mountView()
    await openSeparate()
    await chooseTab('Digitar código')
    await searchCode('084')

    expect(bodyButton('2 L')).toBeDefined()
    expect(bodyButton('5 L')).toBeDefined()
    expect(bodyButton('Tudo · 7,5 L')).toBeDefined()
  })

  it('searches the code as the fields show it when "Buscar" is clicked without touching the prefix', async () => {
    // Production 13 · case 1 (review R16): the button searched "008", without "OP-2026-"
    const byCode = vi.spyOn(productionService, 'getLotByCode').mockResolvedValue(LOT)
    await mountView()
    await openSeparate()
    await chooseTab('Digitar código')
    await searchCode('008')

    expect(byCode).toHaveBeenCalledWith('OP-2026-008')
    expect(dialog().textContent).not.toContain('Lote não encontrado.')
  })

  it('lets nothing be chosen in an expired lot', async () => {
    // Production 13 · cases 4 and 6 (review R17)
    vi.spyOn(productionService, 'getLotByCode').mockResolvedValue({ ...LOT, status: 'expired' })
    const separate = vi.spyOn(productionService, 'separate')
    await mountView()
    await openSeparate()
    await chooseTab('Digitar código')
    await searchCode('084')

    const chips = [...dialog().querySelectorAll<HTMLElement>('[data-part="portion-chip"]')]
    expect(chips).toHaveLength(5)
    expect(chips.every((chip) => chip.getAttribute('aria-disabled') === 'true')).toBe(true)
    expect(chips[0]!.getAttribute('aria-label')).toBe('Porção 1: Lote vencido')
    chips[0]!.click()
    await flushPromises()
    expect(dialog().querySelector('[data-part="expired-lot"]')!.textContent).toContain('Lote vencido não pode ser separado.')
    expect(bodyButton('2 porções')).toBeUndefined()
    expect(bodyButton('Separar')!.disabled).toBe(true)
    expect(separate).not.toHaveBeenCalled()
  })

  it('writes the summary one fact per line', async () => {
    // Production 13 · case 7 (review R18): the portions ran into the total ("12 unPorção 1")
    vi.spyOn(productionService, 'getLotByCode').mockResolvedValue(LOT)
    await mountView()
    await openSeparate()
    await chooseTab('Digitar código')
    await searchCode('084')
    await click('2 porções')

    const summary = dialog().querySelector('[data-part="separate-summary"]')!
    expect(summary.querySelector('dt')!.textContent).toBe('Separar 2 porções')
    expect(summary.querySelector('dd')!.textContent).toBe('4 L')
    expect(summary.querySelector('[data-part="separate-portions"]')!.textContent).toBe('Porção 1 e Porção 2')
    expect(summary.querySelector('[data-part="separate-kept"]')!.textContent!.replace(/\s+/g, ' ').trim()).toBe(
      'Ficam guardados 5,5 L · Porção 3, Porção 4 e Restante',
    )
  })

  it('opens on the suggested lot of a preset', async () => {
    // case 13
    const byCode = vi.spyOn(productionService, 'getLotByCode').mockResolvedValue(LOT)
    await mountView()
    const SeparateDialog = (await import('../components/SeparateDialog.vue')).default
    const preset = mount(
      { render: () => h(BaseTooltipProvider, () => h(SeparateDialog, { open: true, preset: { itemId: LOT.item.id, suggestedLotCode: 'OP-2026-084' } })) },
      { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await flushPromises()

    expect(byCode).toHaveBeenCalledWith('OP-2026-084')
    const inputs = [...document.body.querySelectorAll<HTMLInputElement>('[role="dialog"] input')]
    expect(inputs.map((input) => input.value)).toEqual(['OP-2026-', '084'])
    preset.unmount()
  })
})

describe('SeparateDialog without lot', () => {
  const tabLabels = () =>
    wrapper!
      .findAllComponents(BaseSegmentedControl)
      .find((control) => control.props('legend') === 'Como separar')!
      .props('options')
      .map((option: { label: string }) => option.label)

  it('offers "Sem lote" only while some item still has it stored', async () => {
    // Production 13 · case 10 (review R19)
    await mountView()
    await openSeparate()
    expect(tabLabels()).toEqual(['Ler QR Code', 'Digitar código'])
    wrapper!.unmount()
    document.body.innerHTML = ''

    vi.mocked(productionService.searchUnlottedItems).mockResolvedValue([
      { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c04', name: 'Caldo de Frango', unit: 'l', unlotted_stored_quantity: '3.000' },
    ])
    await mountView()
    await openSeparate()
    expect(tabLabels()).toEqual(['Ler QR Code', 'Digitar código', 'Sem lote'])
  })

  it('refuses a quantity above the unlotted balance', async () => {
    // case 12
    vi.mocked(productionService.searchUnlottedItems).mockResolvedValue([
      { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c04', name: 'Caldo de Frango', unit: 'l', unlotted_stored_quantity: '3.000' },
    ])
    const separate = vi.spyOn(productionService, 'separate')
    await mountView()
    const SeparateDialog = (await import('../components/SeparateDialog.vue')).default
    const preset = mount(
      { render: () => h(BaseTooltipProvider, () => h(SeparateDialog, { open: true, preset: { itemId: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c04', suggestedLotCode: null } })) },
      { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await flushPromises()

    expect(document.body.textContent).toContain('Sem lote disponível: 3 L')
    await typeDecimal(document.body.querySelector<HTMLInputElement>('input[name="unlottedQuantity"]')!, '4')
    await click('Separar 4 L')

    expect(separate).not.toHaveBeenCalled()
    expect(document.body.textContent).toContain('Só 3 L guardados sem lote.')
    preset.unmount()
  })
})

describe('ReturnDialog', () => {
  async function openReturn(entryIndex: number) {
    await groups()[1]!.findAll('button')[entryIndex]!.trigger('click')
    await flushPromises()
  }

  it('returns intact portions before any consumption', async () => {
    // case 14
    vi.spyOn(productionService, 'getLot').mockResolvedValue(separatedLot())
    const back = vi.spyOn(productionService, 'returnSeparated').mockResolvedValue({ lot: LOT, leftovers: [] })
    await mountView()
    await openReturn(1)

    expect(dialog().textContent).toContain('Porções que voltam intactas')
    await dialogClick('Devolver')

    expect(back).toHaveBeenCalledWith({
      lot_id: LOT_ID,
      portions: [
        { portion_id: LOT.portions[0]!.id, outcome: 'intact' },
        { portion_id: LOT.portions[1]!.id, outcome: 'intact' },
      ],
    })
    expect(wrapper!.text()).toContain('Devolvido ao estoque: 4 L do lote OP-2026-084.')
  })

  it('checks the sum after a consumption and refuses a wrong one', async () => {
    // case 15
    vi.mocked(productionService.listSeparations).mockResolvedValue(
      page([{ ...SEPARATIONS[1]!, entries: [SEPARATIONS[1]!.entries[0]!, { ...SEPARATIONS[1]!.entries[1]!, quantity: '2.500' }] }]),
    )
    vi.spyOn(productionService, 'getLot').mockResolvedValue(separatedLot())
    const back = vi.spyOn(productionService, 'returnSeparated')
    await mountView()
    await groups()[0]!.findAll('button')[1]!.trigger('click')
    await flushPromises()

    expect(dialog().textContent).toContain('Como cada porção volta')
    await dialogClick('Devolver')
    expect(back).not.toHaveBeenCalled()
    expect(dialog().querySelector('[data-part="total-error"]')!.textContent).toBe('A devolução soma 4 L, mas há 2,5 L separados deste lote.')
  })

  it('opens the leftover label after a partial return and prints it', async () => {
    // cases 15 and 16
    vi.mocked(productionService.listSeparations).mockResolvedValue(
      page([{ ...SEPARATIONS[1]!, entries: [SEPARATIONS[1]!.entries[0]!, { ...SEPARATIONS[1]!.entries[1]!, quantity: '2.500' }] }]),
    )
    vi.spyOn(productionService, 'getLot').mockResolvedValue(separatedLot())
    const leftover = { id: '3c4d5e6f-7a8b-4c9d-8e0f-1a2b3c4d5e06', number: 6, kind: 'leftover' as const, label: 'Sobra da Porção 1', quantity: '0.500', status: 'label_pending' as const }
    const back = vi.spyOn(productionService, 'returnSeparated').mockResolvedValue({ lot: LOT, leftovers: [leftover] })
    const leftoverLabels = {
      ...LOT_LABELS,
      labels: [
        ...LOT_LABELS.labels,
        {
          portion_id: leftover.id,
          portion_number: 6,
          label: 'Sobra da Porção 1',
          quantity: '0.500',
          status: 'label_pending' as const,
          printable: true,
          not_printable_reason: null,
          last_printed_at: null,
          last_printed_by_name: null,
          print_count: 0,
        },
      ],
    }
    vi.spyOn(productionService, 'getLotLabels').mockResolvedValue(leftoverLabels)
    const record = vi.spyOn(productionService, 'registerLabelPrints').mockResolvedValue(leftoverLabels)
    await mountView()
    await groups()[0]!.findAll('button')[1]!.trigger('click')
    await flushPromises()

    wrapper!.findAllComponents(BaseSegmentedControl).find((control) => control.props('legend') === 'Como volta a Porção 1 de 4')!.vm.$emit('update:modelValue', 'partial')
    await flushPromises()
    await typeDecimal(dialog().querySelector<HTMLInputElement>('input[aria-label="Quantidade que volta da Porção 1 de 4"]')!, '0,5')
    expect(dialog().querySelector('[data-part="check"]')!.textContent).toBe('0,5 L + 2 L = 2,5 L')
    expect(dialog().querySelector('[data-part="leftover-note"]')!.textContent).toContain('Sobra da Porção 1 de 4 · 0,5 L')
    await click('Devolver e ver etiqueta')

    expect(back).toHaveBeenCalledWith({
      lot_id: LOT_ID,
      portions: [
        { portion_id: LOT.portions[0]!.id, outcome: 'partial', quantity: '0.500' },
        { portion_id: LOT.portions[1]!.id, outcome: 'intact' },
      ],
    })
    expect(dialog().textContent).toContain('Etiqueta da sobra')
    expect(dialog().textContent).toContain('MOLHO DE TOMATE BASE - 0,5 L')
    await click('Imprimir 1 etiqueta')
    expect(record).toHaveBeenCalledWith(LOT_ID, [leftover.id])
  })

  it('warns of the coverage and does not block the return', async () => {
    // case 17
    vi.spyOn(productionService, 'getLot').mockResolvedValue(separatedLot())
    vi.spyOn(productionService, 'returnSeparated').mockResolvedValue({ lot: LOT, leftovers: [] })
    await mountView()
    await openReturn(1)

    expect(dialog().querySelector('[data-part="coverage-warning"]')!.textContent).toContain('OP-2026-092 ficará sem cobertura.')
    expect(dialog().querySelector('[data-part="coverage-warning"]')!.textContent).toContain('faltarão 2 L')
    expect([...dialog().querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Devolver')!.disabled).toBe(false)
  })
})

describe('the cook', () => {
  it('separates, returns and registers the loss', async () => {
    // case 19
    await mountView('cook')

    expect(bodyButton('Separar insumo')).toBeDefined()
    expect(groups()[1]!.findAll('button').map((button) => button.text())).toEqual(['Devolver', 'Devolver'])
    expect(groups()[2]!.findAll('button').map((button) => button.text())).toEqual(['Registrar perda'])
  })
})
