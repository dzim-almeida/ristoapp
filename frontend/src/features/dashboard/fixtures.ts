// Test data of the dashboard: a context with 8 closed cycles, with 3 cycles (S1) and with none (S2).
// The names and ids are invented.
import type { Context, CycleRef } from './types'

function cycle(index: number): CycleRef {
  const ids = [
    '5b1f0c3e-7a6d-4c2e-9f10-000000000001',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000002',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000003',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000004',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000005',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000006',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000007',
    '5b1f0c3e-7a6d-4c2e-9f10-000000000008',
  ]
  // Newest first: the last closed cycle ends on 2026-11-29
  const endDay = `2026-11-${String(29 - index * 7).padStart(2, '0')}`
  const startDay = `2026-11-${String(22 - index * 7).padStart(2, '0')}`
  return {
    execution_id: ids[index],
    code: `CT-00${82 - index}`,
    start_day: startDay,
    end_day: endDay,
    start_cut_at: `${startDay}T07:00:00Z`,
    end_cut_at: `${endDay}T07:00:00Z`,
    from_at: `${startDay}T07:00:00.000001Z`,
    to_at: `${endDay}T07:00:00.000001Z`,
    revised_at: null,
  }
}

export const CONTEXT_8_CYCLES: Context = {
  generated_at: '2026-12-07T12:40:00Z',
  cycles: Array.from({ length: 8 }, (_, index) => cycle(index)),
  latest_closing: {
    execution_id: '5b1f0c3e-7a6d-4c2e-9f10-000000000001',
    code: 'CT-0082',
    cut_at: '2026-11-29T07:00:00Z',
    day: '2026-11-29',
    complete: true,
    missing_items: 0,
    reversed: false,
  },
}

export const CONTEXT_3_CYCLES: Context = { ...CONTEXT_8_CYCLES, cycles: CONTEXT_8_CYCLES.cycles.slice(0, 3) }

export const CONTEXT_NO_CYCLE: Context = { ...CONTEXT_8_CYCLES, cycles: [], latest_closing: null }
