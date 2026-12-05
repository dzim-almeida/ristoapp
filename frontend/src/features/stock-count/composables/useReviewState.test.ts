import { describe, expect, it } from 'vitest'

import { PENDINGS } from '../fixtures'
import { useReviewState } from './useReviewState'

const [RECOUNT, SURPLUS, LABEL] = PENDINGS.required as [(typeof PENDINGS.required)[number], (typeof PENDINGS.required)[number], (typeof PENDINGS.required)[number]]

describe('useReviewState', () => {
  it('keeps the causes, with the four of the validation, and forgets a recounted item', () => {
    // Stock-Count 11 · case 07, Stock-Count 19
    const state = useReviewState()
    state.setCause('b', 'breakage')
    expect(state.causeOf('b')).toBe('breakage')
    // An old cause of the result is read as unidentified: the validation takes only four
    expect(state.causeOf('c', 'count_error')).toBe('unidentified')
    expect(state.causeOf('d', 'waste')).toBe('waste')

    state.forget('b')
    expect(state.causeOf('b')).toBe('unidentified')
  })

  it('resolves, undoes and counts the pendings; a recount is never resolved on the screen', () => {
    // Stock-Count 19 · case 12
    const state = useReviewState()
    expect(state.resolvedCount(PENDINGS.required)).toBe(0)

    state.acceptSurplus(SURPLUS.item.id, 'Sobra conferida na câmara fria.')
    state.resolveLabel(LABEL.label!.portion_id, 'return')
    expect(state.resolutionOf(SURPLUS)).toEqual({ kind: 'surplus', reason: 'Sobra conferida na câmara fria.' })
    expect(state.resolutionOf(LABEL)).toEqual({ kind: 'label', action: 'return' })
    expect(state.resolutionOf(RECOUNT)).toBeNull()
    expect(state.resolvedCount(PENDINGS.required)).toBe(2)

    state.undo(LABEL)
    expect(state.resolutionOf(LABEL)).toBeNull()
  })

  it('drops the resolutions whose pending left and keeps the others', () => {
    // Stock-Count 19 §10.2
    const state = useReviewState()
    state.acceptSurplus(SURPLUS.item.id, 'Sobra conferida na câmara fria.')
    state.resolveLabel(LABEL.label!.portion_id, 'justify', 'Etiqueta caiu da embalagem.')
    state.prune([SURPLUS])
    expect(state.resolutionOf(SURPLUS)).not.toBeNull()
    expect(state.resolutionOf(LABEL)).toBeNull()
  })

  it('builds the body: the purchases, a cause for every divergent item and the resolutions', () => {
    // Stock-Count 11 · case 08, Stock-Count 19 · case 16
    const state = useReviewState()
    state.setCause('short-1', 'breakage')
    state.acceptSurplus(SURPLUS.item.id, 'Sobra conferida na câmara fria.')
    state.resolveLabel(LABEL.label!.portion_id, 'justify', 'Etiqueta caiu da embalagem.')

    expect(
      state.body(true, [
        { id: 'short-1', cause: null },
        { id: 'short-2', cause: null },
        { id: 'surplus-1', cause: 'count_error' },
      ]),
    ).toEqual({
      purchases_attested: true,
      causes: [
        { item_id: 'short-1', cause: 'breakage' },
        { item_id: 'short-2', cause: 'unidentified' },
        { item_id: 'surplus-1', cause: 'unidentified' },
      ],
      accepted_surpluses: [{ item_id: SURPLUS.item.id, reason: 'Sobra conferida na câmara fria.' }],
      found_labels: [{ portion_id: LABEL.label!.portion_id, action: 'justify', reason: 'Etiqueta caiu da embalagem.' }],
    })
  })
})
