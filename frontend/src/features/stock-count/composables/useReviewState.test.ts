import { describe, expect, it } from 'vitest'

import { PENDINGS } from '../fixtures'
import type { Pending } from '../types'
import { useReviewState } from './useReviewState'

const surplus = PENDINGS.required[1]! as Pending
const used = PENDINGS.required[2]! as Pending
const usedPortion = used.label!.portion_id
const surplusItem = surplus.item.id

describe('useReviewState', () => {
  it('sends a discarded label with its cause and its justification, and an unread one without them (case 04)', () => {
    const state = useReviewState()
    state.resolveDiscard('p-1', 'Vencida', 'Porção vencida, descartada antes da contagem.')
    state.resolveUnread('p-2')
    expect(state.body(true, [])).toMatchObject({
      discards: [{ portion_id: 'p-1', cause: 'Vencida', reason: 'Porção vencida, descartada antes da contagem.' }],
      unread_labels: [{ portion_id: 'p-2' }],
      causes: [],
    })
  })

  it('does not resolve a discard without a justification of 10 characters (case 04a)', () => {
    const state = useReviewState()
    expect(state.resolveDiscard('p-1', 'Estragou', 'x'.repeat(9))).toBe(false)
    expect(state.resolutionOf(unreadPending('p-1'))).toBeNull()
    expect(state.resolveDiscard('p-1', 'Estragou', 'x'.repeat(10))).toBe(true)
  })

  it('keeps the difference of a surplus as it is, without a reason, and enters the surplus with a reason (case 04b)', () => {
    const state = useReviewState()
    state.resolveSurplusKept(surplusItem)
    expect(state.body(true, [])).toMatchObject({ kept_surpluses: [surplusItem], accepted_surpluses: [] })
    state.undo(surplus)
    state.resolveSurplusEntry(surplusItem, 'Entrada conferida com a nota fiscal.')
    expect(state.body(true, [])).toMatchObject({
      accepted_surpluses: [{ item_id: surplusItem, reason: 'Entrada conferida com a nota fiscal.' }],
      kept_surpluses: [],
    })
  })

  it('registers the reversal of a read used label for the validation, with no password until the validation (case 06)', () => {
    // Stock-Count 32 §16 · case 06 and revision 4: the password comes from the validation dialog
    const state = useReviewState()
    expect(state.registerReversal(usedPortion, 'Porção achada na geladeira: a leitura foi feita por engano.')).toBe(true)
    expect(state.resolutionOf(used)).toMatchObject({ kind: 'label', resolution: { kind: 'reversal' } })
    expect(state.reversalCount()).toBe(1)
    expect(state.body(true, [])).toMatchObject({ read_reversals: [usedPortion], found_labels: [] })
    expect(state.body(true, []).password).toBeUndefined()
    expect(state.body(true, [], 'senha-do-admin')).toMatchObject({ read_reversals: [usedPortion], password: 'senha-do-admin' })
    state.undo(used)
    const undone = state.body(true, [], 'senha-do-admin')
    expect(state.reversalCount()).toBe(0)
    expect(undone.read_reversals).toEqual([])
    expect(undone.password).toBeUndefined()
  })

  it('does not register a reversal without a justification of 10 characters', () => {
    const state = useReviewState()
    expect(state.registerReversal(usedPortion, 'curta')).toBe(false)
    expect(state.resolutionOf(used)).toBeNull()
  })

  it('justifies a used label with at least 10 characters and sends no password for it', () => {
    const state = useReviewState()
    expect(state.justifyUsed(usedPortion, 'curta')).toBe(false)
    expect(state.justifyUsed(usedPortion, 'A porção continua usada na cozinha.')).toBe(true)
    const body = state.body(true, [])
    expect(body).toMatchObject({
      found_labels: [{ portion_id: usedPortion, action: 'justify', reason: 'A porção continua usada na cozinha.' }],
      read_reversals: [],
    })
    expect(body.password).toBeUndefined()
  })

  it('forgets the decisions of an item that is recounted or excluded', () => {
    const state = useReviewState()
    state.resolveSurplusKept(surplusItem)
    state.forget(surplusItem)
    expect(state.body(true, [])).toMatchObject({ kept_surpluses: [] })
  })
})

/** A pending of an unread label, the way the drawer sees it (used only to read resolutions). */
function unreadPending(portionId: string): Pending {
  return { ...used, kind: 'used_label_found', label: { portion_id: portionId, lot_code: 'L-1', label: 'Porção', label_code: 'L-1-1' } }
}
