import { describe, expect, it } from 'vitest'

import { useReviewState } from './useReviewState'

describe('useReviewState', () => {
  it('accepts, undoes and forgets a recounted item', () => {
    // Stock-Count 11 · case 07
    const state = useReviewState()
    state.accept('a')
    state.accept('b')
    state.undo('a')
    state.setCause('b', 'breakage')
    expect(state.isAccepted('a')).toBe(false)
    expect(state.isAccepted('b')).toBe(true)

    state.forget('b')
    expect(state.isAccepted('b')).toBe(false)
    expect(state.causeOf('b')).toBe('unidentified')
    expect(state.acceptedCount.value).toBe(0)
  })

  it('builds the body: the accepted moved items and a cause for every divergent item', () => {
    // Stock-Count 11 · case 08
    const state = useReviewState()
    state.accept('moved-1')
    state.accept('gone')
    state.setCause('short-1', 'breakage')

    expect(
      state.body(
        ['moved-1', 'moved-2'],
        [
          { id: 'short-1', cause: null },
          { id: 'short-2', cause: null },
          { id: 'surplus-1', cause: 'count_error' },
        ],
      ),
    ).toEqual({
      accepted_moved_item_ids: ['moved-1'],
      causes: [
        { item_id: 'short-1', cause: 'breakage' },
        { item_id: 'short-2', cause: 'unidentified' },
        { item_id: 'surplus-1', cause: 'count_error' },
      ],
    })
  })
})
