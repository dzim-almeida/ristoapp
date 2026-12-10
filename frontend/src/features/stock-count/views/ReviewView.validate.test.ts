// ReviewView: 'Validar e baixar': the body, the irregular pot, the reversal and the refusals.
import { flushPromises } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME } from '../constants'
import { executionInProgress, PENDINGS, POT_LABEL } from '../test-support/fixtures'
import { stockCountService } from '../service'
import {
  LABEL,
  POT,
  RECOUNT,
  SENT,
  SURPLUS,
  buttonIn,
  dialogButton,
  mountView,
  openPendings,
  openValidate,
  pendingCard,
  resolveSurplusAndLabel,
  reverseLabel,
  router,
  setupReviewView,
  typeValidatePassword,
  validateButton,
  validatePassword,
} from '../test-support/review-view-harness'

setupReviewView()

describe('ReviewView', () => {
  it('validates with the purchases, no causes (D7), the surplus entered and the used label justified', async () => {
    // Stock-Count 11 · case 37, Stock-Count 19 · case 20; Stock-Count 32 D7
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [SURPLUS, LABEL] })
    const validate = vi.spyOn(stockCountService, 'validateExecution').mockResolvedValue(executionInProgress({ status: 'completed' }))
    await mountView()
    await resolveSurplusAndLabel()
    dialogButton('Fechar').click()
    await flushPromises()

    await openValidate()
    dialogButton('Validar e baixar').click()
    await flushPromises()

    expect(validate).toHaveBeenCalledWith(SENT.id, {
      purchases_attested: true,
      causes: [],
      accepted_surpluses: [{ item_id: SURPLUS.item.id, reason: 'Sobra conferida na câmara fria.' }],
      kept_surpluses: [],
      found_labels: [{ portion_id: LABEL.label!.portion_id, action: 'justify', reason: 'A porção continua usada na cozinha.' }],
      discards: [],
      unread_labels: [],
      irregular_pots: [],
      read_reversals: [],
    })
    expect(router.currentRoute.value.name).toBe(RESULT_ROUTE_NAME)
  })

  it('keeps "Validar e baixar" off with an irregular pot, and sends the accepted weight with the new label (case 05)', async () => {
    // Stock-Count 32 §16 · case 05, §10.2, §12 and decision 153 (revision 5: no frame)
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [POT] })
    const labels = vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue([POT_LABEL])
    const validate = vi.spyOn(stockCountService, 'validateExecution').mockResolvedValue(executionInProgress({ status: 'completed' }))
    await mountView()
    expect(validateButton().attributes()).toHaveProperty('disabled')

    await openPendings()
    buttonIn(pendingCard('pot_irregular'), 'Aceitar o peso')[0]!.click()
    await flushPromises()
    expect(labels).toHaveBeenCalledWith(SENT.id, POT.item.id)
    const dialog = [...document.querySelectorAll<HTMLElement>('[role="dialog"]')].at(-1)!
    expect(dialog.textContent).toContain('O pote pesou 1,25 kg, acima do saldo de 1 kg em mais de 5%.')
    const reason = dialog.querySelector<HTMLTextAreaElement>('textarea')!
    reason.value = 'Pote completado com molho do mesmo lote.'
    reason.dispatchEvent(new Event('input'))
    await flushPromises()
    buttonIn(dialog, 'Aceitar o peso').at(-1)!.click()
    await flushPromises()
    expect(document.querySelector('[data-part="pendings-resolved"]')!.textContent).toBe('1 de 1 resolvidas')
    dialogButton('Fechar').click()
    await flushPromises()
    expect(validateButton().attributes()).not.toHaveProperty('disabled')

    await openValidate()
    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(validate).toHaveBeenCalledWith(
      SENT.id,
      expect.objectContaining({ irregular_pots: [{ portion_id: POT_LABEL.portion_id, reason: 'Pote completado com molho do mesmo lote.', reissue_label: true }] }),
    )
  })

  it('sends the reversal with the password typed at the validation; a wrong one writes nothing and clears the field (case 06)', async () => {
    // Stock-Count 32 §16 · case 06 and revision 4; Stock-Count 16 D5 and decision 172 (INVALID_PASSWORD refuses the whole validation)
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [LABEL] })
    const validate = vi
      .spyOn(stockCountService, 'validateExecution')
      .mockRejectedValueOnce(new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }))
      .mockResolvedValue(executionInProgress({ status: 'completed' }))
    await mountView()
    await reverseLabel()
    dialogButton('Fechar').click()
    await flushPromises()

    await openValidate()
    await typeValidatePassword('senha-errada')
    dialogButton('Validar e baixar').click()
    await flushPromises()

    expect(validate).toHaveBeenLastCalledWith(SENT.id, expect.objectContaining({ read_reversals: [LABEL.label!.portion_id], password: 'senha-errada', found_labels: [] }))
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Senha incorreta.')
    expect(validatePassword()!.value).toBe('')
    expect(router.currentRoute.value.name).toBe(REVIEW_ROUTE_NAME)

    await typeValidatePassword('senha-do-admin')
    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(validate).toHaveBeenLastCalledWith(SENT.id, expect.objectContaining({ read_reversals: [LABEL.label!.portion_id], password: 'senha-do-admin' }))
    expect(router.currentRoute.value.name).toBe(RESULT_ROUTE_NAME)
  })

  it('shows the names of SURPLUS_WITHOUT_COST and COUNT_BALANCE_NEGATIVE', async () => {
    // Stock-Count 19 · case 21
    const refused = (code: string) =>
      new ApiError(409, code, 'x', undefined, [{ field: 'item_id', message: 'Molho de Pimenta Artesanal' }, { field: 'item_id', message: 'Vodka Importada 1 L' }])
    vi.spyOn(stockCountService, 'validateExecution').mockRejectedValueOnce(refused('SURPLUS_WITHOUT_COST')).mockRejectedValueOnce(refused('COUNT_BALANCE_NEGATIVE'))
    await mountView()
    await openValidate()
    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(document.querySelector('[data-part="validate-error"]')!.textContent).toContain('Há sobra em insumo sem custo médio. Lance a Entrada antes de validar.')
    expect(document.querySelector('[data-part="refused-names"]')!.textContent).toBe('Molho de Pimenta ArtesanalVodka Importada 1 L')

    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(document.querySelector('[data-part="validate-error"]')!.textContent).toContain('A baixa deixaria o estoque negativo. Peça a recontagem dos insumos.')
    expect(document.querySelector('[data-part="refused-names"]')!.textContent).toBe('Molho de Pimenta ArtesanalVodka Importada 1 L')
  })

  it('turns the dialog into F06 on VALIDATION_PENDINGS and "Ver pendências" opens the drawer', async () => {
    // Stock-Count 19 §7 and §9.7
    vi.spyOn(stockCountService, 'validateExecution').mockRejectedValue(
      new ApiError(409, 'VALIDATION_PENDINGS', 'x', undefined, [{ field: 'recount', message: 'Cerveja Long Neck 355 ml' }]),
    )
    await mountView()
    const reads = vi.mocked(stockCountService.getPendings).mock.calls.length
    await openValidate()
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [RECOUNT] })
    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Apareceu uma pendência')
    expect(document.querySelector('[data-part="new-pending"]')!.textContent).toContain('Cerveja Long Neck 355 ml: meça de novo')
    expect(vi.mocked(stockCountService.getPendings).mock.calls.length).toBeGreaterThan(reads)

    dialogButton('Ver pendências').click()
    await flushPromises()
    expect(document.querySelector('[data-part="pending"][data-kind="recount"]')).not.toBeNull()
  })

  it('validates without reading the divergent items: there are no causes to send (D7)', async () => {
    // Stock-Count 32 D7: the screen has no cause column, so the body goes with `causes: []`
    vi.mocked(stockCountService.getPendings).mockResolvedValue({ ...PENDINGS, required: [], unread_labels: [] })
    const validate = vi.spyOn(stockCountService, 'validateExecution').mockResolvedValue(executionInProgress({ status: 'completed' }))
    await mountView()

    await openValidate()
    dialogButton('Validar e baixar').click()
    await flushPromises()
    expect(stockCountService.listAllResultItems).not.toHaveBeenCalledWith(expect.anything(), 'shortage')
    expect(validate).toHaveBeenCalledWith(SENT.id, expect.objectContaining({ causes: [], read_reversals: [] }))
  })
})
