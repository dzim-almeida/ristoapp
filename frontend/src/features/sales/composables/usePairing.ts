import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'

import { NEW_POSTING_ROUTE_NAME } from '../constants'
import { usePostingDraftStore } from '../store'
import { salesService } from '../service'
import type { LinkInput, PairingLink, PairingProduct, ProductRowInput } from '../types'
import { computeCounts, computeCoverage } from '../utils'

/** The target of a link, without the product (the composable adds code and name). */
export type LinkTarget =
  | { target_kind: 'recipe'; recipe_id: string }
  | { target_kind: 'resale_item'; item_id: string; mark_as_resale?: boolean }
  | { target_kind: 'ignore' }

const SAVE_FAILED = 'Não foi possível salvar o vínculo. Tente de novo.'
const LINK_GONE = 'Este vínculo já não existe.'
const LOAD_FAILED = 'Não foi possível carregar o pareamento.'

/**
 * The pairing of the uploaded rows (Sales 12 §8): resolved once on entering, then each action
 * changes only its row (D1); coverage and counts are computed again on the screen.
 */
export function usePairing() {
  const draft = usePostingDraftStore()
  const router = useRouter()

  const loading = ref(false)
  const loadError = ref<string | null>(null)
  /** The row being saved (its key). */
  const busyKey = ref<string | null>(null)
  const rowErrors = ref<Record<string, string>>({})
  const accepting = ref(false)
  const acceptError = ref<string | null>(null)

  const rows = computed<ProductRowInput[]>(() =>
    (draft.imported?.rows ?? []).map((row) => ({
      code: row.code,
      name: row.name,
      quantity: row.quantity,
      unit_price: row.unit_price,
      revenue: row.revenue,
    })),
  )
  const products = computed(() => draft.pairing ?? [])

  async function load(): Promise<void> {
    loading.value = true
    loadError.value = null
    try {
      draft.setPairing((await salesService.resolveProducts(rows.value)).products)
    } catch (failure) {
      const error = toApiError(failure)
      // The file repeats codes: only a new upload fixes it (§6)
      if (error.code === 'IMPORT_DUPLICATED_CODES') {
        void router.replace({ name: NEW_POSTING_ROUTE_NAME, state: { salesNotice: error.message } })
        return
      }
      loadError.value = LOAD_FAILED
    } finally {
      loading.value = false
    }
  }

  function withLink(product: PairingProduct, link: PairingLink | null): PairingProduct {
    if (link) return { ...product, link, status: link.target_kind === 'ignore' ? 'ignored' : 'linked' }
    // Back to pending, with the original suggestion when there was one (§8)
    return { ...product, link: null, status: product.suggestion ? 'suggested' : 'pending' }
  }

  async function link(product: PairingProduct, target: LinkTarget): Promise<boolean> {
    busyKey.value = product.key
    const { [product.key]: _cleared, ...others } = rowErrors.value
    rowErrors.value = others
    try {
      const body = { code: product.code, name: product.name, ...target } as LinkInput
      draft.updateProduct(withLink(product, await salesService.saveLink(body)))
      return true
    } catch (failure) {
      const error = toApiError(failure)
      // The row keeps its previous target: nothing changed locally
      rowErrors.value = { ...rowErrors.value, [product.key]: error.code === 'LINK_TARGET_INVALID' ? error.message : SAVE_FAILED }
      return false
    } finally {
      busyKey.value = null
    }
  }

  async function unlink(product: PairingProduct): Promise<void> {
    if (!product.link) return
    busyKey.value = product.key
    try {
      await salesService.deleteLink(product.link.id)
      draft.updateProduct(withLink(product, null))
    } catch (failure) {
      if (toApiError(failure).code === 'LINK_NOT_FOUND') {
        draft.updateProduct(withLink(product, null))
        rowErrors.value = { ...rowErrors.value, [product.key]: LINK_GONE }
      } else {
        rowErrors.value = { ...rowErrors.value, [product.key]: SAVE_FAILED }
      }
    } finally {
      busyKey.value = null
    }
  }

  /** The suggestion of the row, as a link. */
  function accept(product: PairingProduct): Promise<boolean> {
    const suggestion = product.suggestion
    if (!suggestion) return Promise.resolve(false)
    return link(product, suggestion.kind === 'ignore' || !suggestion.recipe ? { target_kind: 'ignore' } : { target_kind: 'recipe', recipe_id: suggestion.recipe.id })
  }

  /** Every high-confidence suggestion, all or nothing (D5); the whole pairing comes back. */
  async function acceptAll(): Promise<void> {
    accepting.value = true
    acceptError.value = null
    try {
      draft.setPairing((await salesService.acceptSuggestions(rows.value)).result.products)
    } catch (failure) {
      acceptError.value = `Nenhuma sugestão foi aplicada. ${toApiError(failure).message}`
    } finally {
      accepting.value = false
    }
  }

  return {
    products,
    coverage: computed(() => computeCoverage(products.value)),
    counts: computed(() => computeCounts(products.value)),
    loading,
    loadError,
    busyKey,
    rowErrors,
    accepting,
    acceptError,
    load,
    link,
    unlink,
    accept,
    acceptAll,
  }
}
