import { describe, expect, it } from 'vitest'

import { PENDINGS } from '../test-support/fixtures'
import type { Pending } from '../types'
import { useReviewState } from './useReviewState'

const surplus = PENDINGS.required[1]! as Pending
const used = PENDINGS.required[2]! as Pending
const usedPortion = used.label!.portion_id
const surplusItem = surplus.item.id
const pot: Pending = {
  kind: 'pot_irregular',
  item: { id: surplusItem, name: 'Molho de Tomate Rústico' },
  label: { portion_id: 'd3e4f5a6-b7c8-4d9e-8f0a-1b2c3d4e5f60', lot_code: 'L-0240', label: 'Lote inteiro', label_code: 'L-0240' },
  quantity: '0.250',
  tolerance: '0.050',
  reason: null,
  exit: null,
  use_id: null,
}
const potPortion = pot.label!.portion_id

describe('useReviewState', () => {
  it('accepts the weight of an irregular pot with a reason and the new label, and sends it in irregular_pots (cases 04 and 05)', () => {
    // Stock-Count 32 §10.2, §12 and decision 153
    const state = useReviewState()
    expect(state.resolutionOf(pot)).toBeNull()
    expect(state.body(true, [])).toMatchObject({ irregular_pots: [] })
    expect(state.acceptPot(potPortion, 'curto', true)).toBe(false)
    expect(state.resolutionOf(pot)).toBeNull()
    expect(state.acceptPot(potPortion, 'Pote completado com molho do mesmo lote.', false)).toBe(true)
    expect(state.resolutionOf(pot)).toEqual({ kind: 'pot', resolution: { reason: 'Pote completado com molho do mesmo lote.', reissueLabel: false } })
    expect(state.body(true, [])).toMatchObject({
      irregular_pots: [{ portion_id: potPortion, reason: 'Pote completado com molho do mesmo lote.', reissue_label: false }],
    })
    state.undo(pot)
    expect(state.resolutionOf(pot)).toBeNull()
    expect(state.body(true, [])).toMatchObject({ irregular_pots: [] })
  })

  it('writes one reason for several surpluses, each one kept and undone on its own (Stock-Count 32 D3)', () => {
    const state = useReviewState()
    expect(state.resolveSurplusEntries(['a', 'b'], 'curto')).toBe(false)
    expect(state.body(true).accepted_surpluses).toEqual([])
    expect(state.resolveSurplusEntries(['a', 'b'], 'Compra sem nota lançada.')).toBe(true)
    expect(state.body(true).accepted_surpluses).toEqual([
      { item_id: 'a', reason: 'Compra sem nota lançada.' },
      { item_id: 'b', reason: 'Compra sem nota lançada.' },
    ])
    state.undo({ ...surplus, item: { ...surplus.item, id: 'a' } })
    expect(state.body(true).accepted_surpluses).toEqual([{ item_id: 'b', reason: 'Compra sem nota lançada.' }])
  })

  it('drops an accepted pot whose pending left the answer', () => {
    const state = useReviewState()
    state.acceptPot(potPortion, 'Pote completado com molho do mesmo lote.', true)
    state.prune([pot])
    expect(state.resolutionOf(pot)).not.toBeNull()
    state.prune([])
    expect(state.resolutionOf(pot)).toBeNull()
  })

  it('drops the decision of a label that left the count, so the validation never sends it (pending item 12)', () => {
    // An excluded or recounted item takes its labels out of the plan: the server refuses a decision for a portion
    // that is no longer one of the count (PENDING_ITEM_INVALID), so the body only carries portions still listed.
    const state = useReviewState()
    state.resolveUnread('p-gone')
    state.resolveDiscard('p-kept', 'Vencida', 'Porção vencida, descartada antes da contagem.')
    state.resolveUnread('p-listed')

    state.prune([], new Set(['p-kept', 'p-listed']))

    expect(state.resolutionOfLabel('p-gone')).toBeNull()
    expect(state.body(true, [])).toMatchObject({
      discards: [{ portion_id: 'p-kept' }],
      unread_labels: [{ portion_id: 'p-listed' }],
    })
  })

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

  it('marks items for a recount and lists them, and "forget" or "unmark" take one off (pending item 16)', () => {
    const state = useReviewState()
    state.markRecount('a')
    state.markRecount('b')
    expect(state.recountMarked('a')).toBe(true)
    expect([...state.recountIds()]).toEqual(['a', 'b'])
    state.unmarkRecount('a')
    expect(state.recountMarked('a')).toBe(false)
    state.forget('b')
    expect(state.recountIds()).toHaveLength(0)
  })

  it('takes a snapshot of the decisions and restores it in place of the current ones (Stock-Count 65)', () => {
    const state = useReviewState()
    expect(state.snapshot()).toEqual({ surpluses: [], labels: [], pots: [], recounts: [] })
    state.resolveSurplusEntry('a', 'Compra sem nota lançada.')
    state.resolveSurplusKept('b')
    state.resolveDiscard('p1', 'Vencida', 'Venceu antes da contagem.')
    state.resolveUnread('p2')
    state.justifyUsed('p3', 'A porção continua usada na cozinha.')
    state.acceptPot('p4', 'Pote completado com molho do mesmo lote.', false)
    state.markRecount('c')
    const draft = state.snapshot()
    expect(draft).toEqual({
      surpluses: [
        { item_id: 'a', kind: 'entry', reason: 'Compra sem nota lançada.' },
        { item_id: 'b', kind: 'kept' },
      ],
      labels: [
        { portion_id: 'p1', kind: 'discard', cause: 'Vencida', reason: 'Venceu antes da contagem.' },
        { portion_id: 'p2', kind: 'unread' },
        { portion_id: 'p3', kind: 'justify', reason: 'A porção continua usada na cozinha.' },
      ],
      pots: [{ portion_id: 'p4', reason: 'Pote completado com molho do mesmo lote.', reissue_label: false }],
      recounts: ['c'],
    })

    const other = useReviewState()
    other.resolveSurplusKept('z')
    // The server sends null for the fields a kind does not have
    other.restore({ ...draft, surpluses: [draft.surpluses[0]!, { item_id: 'b', kind: 'kept', reason: null }] })
    expect(other.snapshot()).toEqual(draft)
    expect(other.body(true)).toEqual(state.body(true))
  })

  it('drops the marks of items that left the count, and clears them once the recount is asked', () => {
    const state = useReviewState()
    state.markRecount('a')
    state.markRecount('b')
    state.pruneRecounts(new Set(['a']))
    expect([...state.recountIds()]).toEqual(['a'])
    state.clearRecounts()
    expect(state.recountIds()).toHaveLength(0)
  })
})

/** A pending of an unread label, the way the drawer sees it (used only to read resolutions). */
function unreadPending(portionId: string): Pending {
  return { ...used, kind: 'used_label_found', label: { portion_id: portionId, lot_code: 'L-1', label: 'Porção', label_code: 'L-1-1' } }
}
