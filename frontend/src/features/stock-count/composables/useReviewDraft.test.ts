import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'

import type { ReviewDraft, ReviewDraftOut } from '../schemas/review-draft.schema'
import { stockCountService } from '../service'
import { useReviewDraft } from './useReviewDraft'
import { useReviewState } from './useReviewState'

const EMPTY: ReviewDraft = { surpluses: [], labels: [], pots: [], recounts: [] }
const answer = (version: number, draft: ReviewDraft = EMPTY): ReviewDraftOut => ({
  version,
  draft,
  updated_at: version ? '2026-11-24T12:30:00Z' : null,
  updated_by_name: version ? 'Marina Alves' : null,
})
const kept = (itemId: string): ReviewDraft => ({ ...EMPTY, surpluses: [{ item_id: itemId, kind: 'kept' }] })
const apiError = (code: string) => new ApiError(409, code, 'x')
const wait = async (ms = 800) => {
  await vi.advanceTimersByTimeAsync(ms)
  await flushPromises()
}

describe('useReviewDraft', () => {
  const enabled = ref(true)
  const onConflict = vi.fn()
  let state: ReturnType<typeof useReviewState>
  let draft: ReturnType<typeof useReviewDraft>
  let unmount: () => void

  async function start() {
    const wrapper = mount(
      defineComponent({
        setup() {
          state = useReviewState()
          draft = useReviewDraft(ref('exec-1'), enabled, state, onConflict)
          return () => null
        },
      }),
    )
    unmount = () => wrapper.unmount()
    await flushPromises()
  }

  beforeEach(() => {
    vi.useFakeTimers()
    enabled.value = true
    onConflict.mockReset()
    vi.spyOn(stockCountService, 'getReviewDraft').mockResolvedValue(answer(0))
    vi.spyOn(stockCountService, 'saveReviewDraft').mockImplementation(async (_id, body) => answer(body.version + 1, body.draft))
  })
  afterEach(() => {
    unmount()
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('restores the saved decisions when the review opens, without saving them again', async () => {
    vi.mocked(stockCountService.getReviewDraft).mockResolvedValue(answer(3, kept('a')))
    await start()
    await wait()
    expect(state.snapshot()).toEqual(kept('a'))
    expect(draft.restores.value).toBe(1)
    expect(draft.indicator.value).toBe('saved')
    expect(draft.unsaved.value).toBe(false)
    expect(stockCountService.saveReviewDraft).not.toHaveBeenCalled()
  })

  it('saves 800 ms after the last change, with the version read, one write at a time', async () => {
    let release!: (out: ReviewDraftOut) => void
    vi.mocked(stockCountService.saveReviewDraft).mockImplementationOnce(() => new Promise((resolve) => (release = resolve)))
    await start()
    state.resolveSurplusKept('a')
    await wait(700)
    expect(stockCountService.saveReviewDraft).not.toHaveBeenCalled()
    expect(draft.unsaved.value).toBe(true)
    await wait(100)
    expect(stockCountService.saveReviewDraft).toHaveBeenCalledExactlyOnceWith('exec-1', { version: 0, draft: kept('a') })
    expect(draft.indicator.value).toBe('saving')

    state.markRecount('c')
    await wait()
    expect(stockCountService.saveReviewDraft).toHaveBeenCalledTimes(1)
    release(answer(1, kept('a')))
    await wait()
    expect(stockCountService.saveReviewDraft).toHaveBeenLastCalledWith('exec-1', { version: 1, draft: { ...kept('a'), recounts: ['c'] } })
    expect(draft.indicator.value).toBe('saved')
    expect(draft.savedAt.value).toBe('2026-11-24T12:30:00Z')
    expect(draft.unsaved.value).toBe(false)
  })

  it('tells a save that failed and saves again on retry', async () => {
    vi.mocked(stockCountService.saveReviewDraft).mockRejectedValueOnce(new Error('offline'))
    await start()
    state.resolveSurplusKept('a')
    await wait()
    expect(draft.indicator.value).toBe('error')
    expect(draft.unsaved.value).toBe(true)
    await draft.retry()
    expect(draft.indicator.value).toBe('saved')
    expect(draft.unsaved.value).toBe(false)
  })

  it('loads the draft of the server over the screen on a version conflict and warns', async () => {
    await start()
    vi.mocked(stockCountService.saveReviewDraft).mockRejectedValueOnce(apiError('REVIEW_DRAFT_VERSION_CONFLICT'))
    vi.mocked(stockCountService.getReviewDraft).mockResolvedValue(answer(5, kept('server')))
    state.resolveSurplusKept('mine')
    await wait()
    expect(state.snapshot()).toEqual(kept('server'))
    expect(onConflict).toHaveBeenCalledOnce()
    await wait()
    expect(stockCountService.saveReviewDraft).toHaveBeenCalledTimes(1)
  })

  it('keeps the decisions of the screen when the draft cannot be read, and saves them once it can', async () => {
    vi.mocked(stockCountService.getReviewDraft).mockRejectedValueOnce(new Error('offline')).mockResolvedValue(answer(2, kept('old')))
    await start()
    expect(draft.indicator.value).toBe('error')
    state.resolveSurplusKept('mine')
    await wait()
    expect(state.snapshot()).toEqual(kept('mine'))
    await wait()
    expect(stockCountService.saveReviewDraft).toHaveBeenCalledExactlyOnceWith('exec-1', { version: 2, draft: kept('mine') })
  })

  it('saves what waits on flush and on leaving the screen, and nothing once the review is over', async () => {
    await start()
    state.resolveSurplusKept('a')
    await draft.flush()
    expect(stockCountService.saveReviewDraft).toHaveBeenCalledTimes(1)
    state.resolveSurplusKept('b')
    await flushPromises()
    unmount()
    expect(stockCountService.saveReviewDraft).toHaveBeenCalledTimes(2)

    await start()
    state.resolveSurplusKept('a')
    await flushPromises()
    enabled.value = false
    await wait()
    unmount()
    expect(stockCountService.saveReviewDraft).toHaveBeenCalledTimes(2)
  })
})
