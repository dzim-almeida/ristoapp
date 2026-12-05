import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseChipGroup, BaseDecimalInput, BaseTooltipProvider } from '@/shared/components'
import type { DeclaredLossRequest } from '@/shared/composables/useDeclaredLoss'

import { LOSS_CLOSED, LOSS_FUTURE, LOSS_NOT_YOURS } from '../constants'
import { ITEM_ID, LOSS_ID, declaredLoss } from '../fixtures'
import { declaredLossesService } from '../service'
import { toLossDraft } from '../utils'
import DeclaredLossDialog from './DeclaredLossDialog.vue'

const SAVED = { id: LOSS_ID, item: { id: ITEM_ID, name: 'Filé mignon', unit: 'kg' as const }, quantity: '2.000', unit: 'kg' as const }
const COUNT = { id: '0c8a3b1e-6f2d-4e7a-9b3c-5d1e2f3a4b5c', code: 'CT-0041' }

let wrapper: VueWrapper | undefined
let queryClient: QueryClient

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'stockist' },
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function openDialog(request: DeclaredLossRequest, onSaved = vi.fn()) {
  queryClient = new QueryClient()
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(DeclaredLossDialog, { open: true, request, onSaved })) },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  await flushPromises()
  return document.querySelector<HTMLElement>('[role="dialog"]')!
}

const button = (panel: HTMLElement, text: string) =>
  [...panel.querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)!

async function fill(quantity: string, cause = 'spoiled') {
  wrapper!.findComponent(BaseDecimalInput).vm.$emit('update:modelValue', quantity)
  wrapper!.findComponent(BaseChipGroup).vm.$emit('update:modelValue', [cause])
  await flushPromises()
}

describe('DeclaredLossDialog: declare (B07 · case 12)', () => {
  it('validates before sending and sends the body of Inventory 29', async () => {
    const declare = vi.spyOn(declaredLossesService, 'declare').mockResolvedValue(SAVED)
    const invalidate = vi.spyOn(QueryClient.prototype, 'invalidateQueries')
    const saved = vi.fn()
    const panel = await openDialog({ mode: 'declare', item: { id: ITEM_ID, name: 'Filé mignon', unit: 'kg' } }, saved)

    expect(panel.textContent).toContain('Declarar perda')
    expect(panel.textContent).toContain('A perda só explica a diferença. Quem baixa o estoque é a contagem.')
    expect(panel.querySelector('[data-part="owner-note"]')!.textContent).toContain('Fica no seu nome (Rafael Souza).')

    button(panel, 'Declarar perda').click()
    await flushPromises()
    expect(declare).not.toHaveBeenCalled()
    expect(panel.textContent).toContain('Informe a quantidade perdida.')
    expect(panel.textContent).toContain('Escolha a causa.')

    await fill('1.5')
    button(panel, 'Declarar perda').click()
    await flushPromises()

    expect(declare).toHaveBeenCalledWith(
      expect.objectContaining({ item_id: ITEM_ID, quantity: '1.500', unit: 'kg', cause: 'spoiled' }),
    )
    expect(typeof declare.mock.calls[0]![0].occurred_at).toBe('string')
    expect(saved).toHaveBeenCalledWith(SAVED, 'declare')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('keeps the last chip as the one cause', async () => {
    const panel = await openDialog({ mode: 'declare', item: { id: ITEM_ID, name: 'Filé mignon', unit: 'kg' } })
    const chips = wrapper!.findComponent(BaseChipGroup)

    chips.vm.$emit('update:modelValue', ['spoiled'])
    await flushPromises()
    chips.vm.$emit('update:modelValue', ['spoiled', 'dropped'])
    await flushPromises()

    expect(chips.props('modelValue')).toEqual(['dropped'])
    expect(panel).not.toBeNull()
  })
})

describe('DeclaredLossDialog: correct (H03 · case 13)', () => {
  it('opens filled, with the item locked, and sends a PATCH', async () => {
    const update = vi.spyOn(declaredLossesService, 'update').mockResolvedValue(SAVED)
    const saved = vi.fn()
    const panel = await openDialog({ mode: 'edit', loss: toLossDraft(declaredLoss()) }, saved)

    expect(panel.textContent).toContain('Corrigir perda declarada')
    expect(panel.textContent).toContain('Declarada por Rafael Souza em')
    expect(panel.querySelector<HTMLInputElement>('input[name="item"]')!.readOnly).toBe(true)
    expect(panel.querySelector('[data-part="counted-warning"]')).toBeNull()
    expect(panel.querySelector('[data-part="owner-note"]')).toBeNull()

    button(panel, 'Salvar correção').click()
    await flushPromises()

    expect(update).toHaveBeenCalledWith(LOSS_ID, expect.objectContaining({ quantity: '2.000', unit: 'kg', cause: 'spoiled' }))
    expect(saved).toHaveBeenCalledWith(SAVED, 'edit')
  })

  it('warns that the count was validated when the admin corrects a counted loss', async () => {
    const panel = await openDialog({ mode: 'edit', loss: toLossDraft(declaredLoss({ situation: 'counted', count: COUNT })) })

    const warning = panel.querySelector('[data-part="counted-warning"]')!
    expect(warning.textContent).toContain('A contagem CT-0041 já foi validada')
    expect(warning.textContent).toContain('Só o administrador corrige agora. O relatório dela muda; o estoque e o CMV, não.')
  })
})

describe('DeclaredLossDialog: refusals (case 14)', () => {
  it.each([
    [new ApiError(403, 'DECLARED_LOSS_NOT_YOURS', 'x'), LOSS_NOT_YOURS],
    [new ApiError(409, 'DECLARED_LOSS_CLOSED', 'x'), LOSS_CLOSED],
    [new ApiError(422, 'DECLARED_LOSS_IN_FUTURE', 'x', { occurred_at: 'x' }), LOSS_FUTURE],
  ])('shows the text of %s', async (error, text) => {
    vi.spyOn(declaredLossesService, 'update').mockRejectedValue(error)
    const saved = vi.fn()
    const panel = await openDialog({ mode: 'edit', loss: toLossDraft(declaredLoss()) }, saved)

    button(panel, 'Salvar correção').click()
    await flushPromises()

    expect(panel.textContent).toContain(text)
    expect(saved).not.toHaveBeenCalled()
  })
})
