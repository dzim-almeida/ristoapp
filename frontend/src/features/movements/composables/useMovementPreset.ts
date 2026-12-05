import { ref, watch, type Ref } from 'vue'
import { useRoute, useRouter, type LocationQuery } from 'vue-router'

/** The parameters of the old shortcuts; they leave the URL at once (Transactions 19 §6.1, 20 D4). */
const PRESET_KEYS = ['novo', 'insumo', 'lote', 'sentido', 'quantidade', 'motivo'] as const

/** The shortcuts of Saída (the lot page) and Ajuste (a stock count) that no longer open anything. */
const GONE = new Set(['saida', 'ajuste'])

/** A repeated parameter (?novo=a&novo=b) counts by its first value. */
function first(query: LocationQuery, key: string): string | null {
  const value = query[key]
  const single = Array.isArray(value) ? value[0] : value
  return typeof single === 'string' ? single : null
}

/** True when the URL asks for a Saída or an Ajuste of a person who could move stock (Transactions 20 D4). */
export function isGoneShortcut(query: LocationQuery, canMove: boolean): boolean {
  return canMove && GONE.has(first(query, 'novo') ?? '')
}

/**
 * The old shortcuts ?novo=saida and ?novo=ajuste (Transactions 14 and 19): Saída, Perda and Ajuste
 * left the app (Inventory 29), so they open nothing and the screen says why. The parameters leave
 * the URL at once; the others (search, page) stay.
 */
export function useMovementPreset(canMove: Ref<boolean>) {
  const route = useRoute()
  const router = useRouter()
  const refused = ref(false)

  watch(
    () => PRESET_KEYS.map((key) => route.query[key]),
    () => {
      if (!PRESET_KEYS.some((key) => key in route.query)) return
      if (isGoneShortcut(route.query, canMove.value)) refused.value = true
      const query = { ...route.query }
      for (const key of PRESET_KEYS) delete query[key]
      void router.replace({ query })
    },
    { immediate: true },
  )

  return { refused }
}
