import { computed, ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { usePostingDraftStore } from '../store'
import { salesService } from '../service'
import type { LinkInput, PairingLink, PairingProduct, ProductRowInput } from '../types'
import { computeCounts, computeCoverage, productRows } from '../utils'

/** The target of a link, without the product (the composable adds code and name). */
export type LinkTarget =
  | { target_kind: 'recipe'; recipe_id: string }
  | { target_kind: 'resale_item'; item_id: string; mark_as_resale?: boolean }
  | { target_kind: 'ignore' }

const SAVE_FAILED = 'Não foi possível salvar a ligação. Tente de novo.'
const LINK_GONE = 'Esta ligação já não existe.'
const LOAD_FAILED = 'Não foi possível carregar os produtos.'

/**
 * The pairing of the uploaded rows (Sales 12 §8): resolved once on entering, then each action
 * changes only its row (D1); coverage and counts are computed again on the screen.
 */
export function usePairing() {
  const draft = usePostingDraftStore()
  const loading = ref(false)
  const loadError = ref<string | null>(null)
  /** The rows being saved (their keys): each one is freed when its own request ends. */
  const busyKeys = ref<string[]>([])
  const markBusy = (key: string) => (busyKeys.value = [...busyKeys.value, key])
  const markFree = (key: string) => (busyKeys.value = busyKeys.value.filter((busy) => busy !== key))
  const rowErrors = ref<Record<string, string>>({})
  const accepting = ref(false)
  const acceptError = ref<string | null>(null)
  const ignoring = ref(false)
  const ignoreError = ref<string | null>(null)
  const undoing = ref(false)
  const undoError = ref<string | null>(null)

  const rows = computed<ProductRowInput[]>(() => productRows(draft.imported))
  const products = computed(() => draft.pairing ?? [])

  let loads = 0

  async function load(): Promise<void> {
    const imported = draft.imported
    const mine = ++loads
    loading.value = true
    loadError.value = null
    try {
      const { products } = await salesService.resolveProducts(rows.value)
      // Another file, or a newer load, meanwhile: this answer is of other rows
      if (mine === loads && draft.imported === imported) draft.setPairing(products)
    } catch (failure) {
      if (mine !== loads || draft.imported !== imported) return
      const error = toApiError(failure)
      // The file repeats codes: only a new upload fixes it (§6)
      loadError.value = error.code === 'IMPORT_DUPLICATED_CODES' ? error.message : LOAD_FAILED
    } finally {
      if (mine === loads) loading.value = false
    }
  }

  function withLink(product: PairingProduct, link: PairingLink | null): PairingProduct {
    if (link) return { ...product, link, status: link.target_kind === 'ignore' ? 'ignored' : 'linked' }
    // Back to pending, with the original suggestion when there was one (§8)
    return { ...product, link: null, status: product.suggestion ? 'suggested' : 'pending' }
  }

  async function link(product: PairingProduct, target: LinkTarget): Promise<boolean> {
    markBusy(product.key)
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
      markFree(product.key)
    }
  }

  /**
   * The server sends a linked row without its suggestion (Sales 03 §5): after undoing, the row asks
   * for it again, so "Aceitar" comes back (Sales 17 D6). Without an answer it stays pending.
   */
  async function withSuggestion(product: PairingProduct): Promise<PairingProduct> {
    const pending = withLink(product, null)
    const row = rows.value.find((candidate) => candidate.code === product.code)
    if (pending.suggestion || !row) return pending
    try {
      const found = (await salesService.resolveProducts([row])).products[0]
      return found && found.key === product.key ? found : pending
    } catch {
      return pending
    }
  }

  async function unlink(product: PairingProduct): Promise<void> {
    if (!product.link) return
    markBusy(product.key)
    try {
      await salesService.deleteLink(product.link.id)
      draft.updateProduct(await withSuggestion(product))
    } catch (failure) {
      if (toApiError(failure).code === 'LINK_NOT_FOUND') {
        draft.updateProduct(withLink(product, null))
        rowErrors.value = { ...rowErrors.value, [product.key]: LINK_GONE }
      } else {
        rowErrors.value = { ...rowErrors.value, [product.key]: SAVE_FAILED }
      }
    } finally {
      markFree(product.key)
    }
  }

  /** The suggestion of the row, as a link. */
  function accept(product: PairingProduct): Promise<boolean> {
    const suggestion = product.suggestion
    if (!suggestion) return Promise.resolve(false)
    if (suggestion.kind === 'resale_item' && suggestion.item) {
      return link(product, { target_kind: 'resale_item', item_id: suggestion.item.id })
    }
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

  /** The "Ignorar" button of a row (Sales 17 D2). */
  function ignore(product: PairingProduct): Promise<boolean> {
    return link(product, { target_kind: 'ignore' })
  }

  /** A batch over the codes of the chosen rows, all or nothing; the whole pairing comes back. */
  async function batch(
    chosen: PairingProduct[],
    call: typeof salesService.ignoreProducts,
    busy: typeof ignoring,
    failed: typeof ignoreError,
    lead: string,
  ): Promise<boolean> {
    busy.value = true
    failed.value = null
    try {
      const { result } = await call(
        rows.value,
        chosen.map((product) => product.code),
      )
      draft.setPairing(result.products)
      return true
    } catch (failure) {
      failed.value = `${lead} ${toApiError(failure).message}`
      return false
    } finally {
      busy.value = false
    }
  }

  /** Many products ignored at once (Sales 16). */
  function ignoreMany(chosen: PairingProduct[]): Promise<boolean> {
    return batch(chosen, salesService.ignoreProducts, ignoring, ignoreError, 'Nenhum produto foi ignorado.')
  }

  /** Many links undone at once (Sales 18): the rows come back with their suggestions. */
  function undoMany(chosen: PairingProduct[]): Promise<boolean> {
    return batch(chosen, salesService.undoLinks, undoing, undoError, 'Nenhuma ligação foi desfeita.')
  }

  return {
    products,
    coverage: computed(() => computeCoverage(products.value)),
    counts: computed(() => computeCounts(products.value)),
    loading,
    loadError,
    busyKeys,
    rowErrors,
    accepting,
    acceptError,
    ignoring,
    ignoreError,
    undoing,
    undoError,
    load,
    link,
    unlink,
    accept,
    acceptAll,
    ignore,
    ignoreMany,
    undoMany,
  }
}
