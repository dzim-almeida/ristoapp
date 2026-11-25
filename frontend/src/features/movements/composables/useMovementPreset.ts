import { ref, watch, type Ref } from 'vue'
import { useRoute, useRouter, type LocationQuery } from 'vue-router'
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

import { REASON_MAX, REASON_MIN } from '../constants'
import type { MovementPreset } from '../types'

/** The parameters of the shortcuts; clear() takes them out of the URL (Transactions 19 §6.1). */
const PRESET_KEYS = ['novo', 'insumo', 'lote', 'sentido', 'quantidade', 'motivo'] as const

const DIRECTIONS = new Map<string, 'increase' | 'decrease'>([
  ['aumento', 'increase'],
  ['reducao', 'decrease'],
])

const uuid = z.uuid()
// Fixed point, up to 999999.999 (3 places); zero is refused below
const QUANTITY = /^\d{1,6}(\.\d{1,3})?$/

/** A repeated parameter (?insumo=a&insumo=b) counts by its first value. */
function first(query: LocationQuery, key: string): string | null {
  const value = query[key]
  const single = Array.isArray(value) ? value[0] : value
  return typeof single === 'string' ? single : null
}

function validId(value: string | null): value is string {
  return value !== null && uuid.safeParse(value).success
}

/**
 * The preset a URL asks for, or null: an invalid or missing parameter, an unknown shortcut or a
 * person who cannot move stock (the cook) opens nothing, without a message (decision D2).
 */
export function parseMovementPreset(query: LocationQuery, canMove: boolean): MovementPreset | null {
  if (!canMove) return null
  const kind = first(query, 'novo')
  const itemId = first(query, 'insumo')
  if (!validId(itemId)) return null

  if (kind === 'saida') {
    const lotId = first(query, 'lote')
    return { kind: 'exit', itemId, lotId }
  }

  if (kind !== 'ajuste') return null
  const direction = DIRECTIONS.get(first(query, 'sentido') ?? '')
  const quantity = first(query, 'quantidade')
  const reason = first(query, 'motivo')?.trim() ?? ''
  if (!direction) return null
  if (quantity === null || !QUANTITY.test(quantity) || compareDecimal(quantity, '0') <= 0) return null
  if (reason.length < REASON_MIN || reason.length > REASON_MAX) return null
  return { kind: 'adjustment', itemId, direction, quantity, reason }
}

/**
 * Opens "Nova Movimentação" from a shortcut of the URL (?novo=saida of the lot page and
 * ?novo=ajuste of a stock count). The parameters leave the URL when the panel closes, and at once
 * when they are invalid; the other parameters (search, page) stay.
 */
export function useMovementPreset(canMove: Ref<boolean>) {
  const route = useRoute()
  const router = useRouter()
  const preset = ref<MovementPreset | null>(null)
  const open = ref(false)

  function clear(): void {
    const query = { ...route.query }
    for (const key of PRESET_KEYS) delete query[key]
    void router.replace({ query })
  }

  watch(
    () => PRESET_KEYS.map((key) => route.query[key]),
    () => {
      if (!PRESET_KEYS.some((key) => key in route.query)) return
      const parsed = parseMovementPreset(route.query, canMove.value)
      if (!parsed) {
        clear()
        return
      }
      preset.value = parsed
      open.value = true
    },
    { immediate: true },
  )

  watch(open, (isOpen) => {
    if (isOpen || !preset.value) return
    preset.value = null
    clear()
  })

  return { preset, open, clear }
}
