import { useMutation } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'
import { compareDecimal } from '@/shared/utils/decimal'

import { PACKAGE_GONE_NOTICE } from '../constants'
import { toPackagePayload } from '../schemas/package-form.schema'
import { inventoryService } from '../service'
import type { Item, ItemPackage, PackageFormRow, PackagePayload } from '../types'
import { useItemCache } from './useItem'
import type { Confirmation } from './useItemStatusActions'

type PackageField = 'name' | 'factorQuantity' | 'factorUnit'

/** API field → dialog field (Inventory 04 §4.7). */
const FIELDS: Record<string, PackageField> = {
  name: 'name',
  factor: 'factorQuantity',
  'factor.quantity': 'factorQuantity',
  'factor.unit': 'factorUnit',
}

/** A notice for the page, or nothing (the role was lost and the session moved elsewhere). */
export type PackageOutcome = { notice: string; tone: 'success' | 'danger' } | null

export type PackageSaveResult =
  | { item: Item }
  | { fields: Partial<Record<PackageField, string>> }
  | { error: string }
  | { outcome: PackageOutcome }

/** What every package write shares: gone package or item, lost role, a changed state. */
function usePackageErrors() {
  const cache = useItemCache()

  async function handle(item: Item, apiError: ApiError): Promise<{ outcome: PackageOutcome } | { error: string }> {
    if (apiError.code === 'FORBIDDEN_ROLE' && (await cache.lostTheRole())) return { outcome: null }
    if (apiError.code === 'PACKAGE_NOT_FOUND') {
      await cache.refresh(item.id)
      return { outcome: { notice: PACKAGE_GONE_NOTICE, tone: 'danger' } }
    }
    if (apiError.code === 'ITEM_NOT_FOUND') {
      // The page turns into "Insumo não encontrado"
      await cache.refresh(item.id)
      return { outcome: null }
    }
    // PACKAGE_LIMIT_REACHED, PACKAGE_IN_USE, SEMI_PREPARED_MANAGED_BY_RECIPE: the item on screen is old
    if (['PACKAGE_LIMIT_REACHED', 'PACKAGE_IN_USE', 'SEMI_PREPARED_MANAGED_BY_RECIPE'].includes(apiError.code)) {
      await cache.refresh(item.id)
    }
    return { error: apiError.message }
  }

  return { cache, handle }
}

/** Saves the package dialog (Inventory 08 §9.5): a new one, or only what changed. */
export function usePackageSave() {
  const { cache, handle } = usePackageErrors()
  const mutation = useMutation({ mutationFn: (run: () => Promise<Item>) => run(), gcTime: 0 })

  /** The changes of an edited package; null when there is none. */
  function changes(item: Item, current: ItemPackage, row: PackageFormRow): Partial<PackagePayload> | null {
    const payload = toPackagePayload(row)
    const body: Partial<PackagePayload> = {}
    if (payload.name !== current.name) body.name = payload.name
    if (payload.factor.unit !== item.unit || compareDecimal(payload.factor.quantity, current.factor_display) !== 0) {
      body.factor = payload.factor
    }
    return Object.keys(body).length ? body : null
  }

  async function save(item: Item, current: ItemPackage | null, row: PackageFormRow): Promise<PackageSaveResult> {
    const body = current ? changes(item, current, row) : toPackagePayload(row)
    if (body === null) return { item } // nothing changed: the dialog just closes
    try {
      const saved = await mutation.mutateAsync(() =>
        current
          ? inventoryService.updatePackage(item.id, current.id, body)
          : inventoryService.createPackage(item.id, body as PackagePayload),
      )
      cache.apply(saved)
      return { item: saved }
    } catch (error) {
      const apiError = toApiError(error)
      const fields: Partial<Record<PackageField, string>> = {}
      for (const [field, message] of Object.entries(apiError.fields)) {
        const target = FIELDS[field]
        if (target && message) fields[target] = message
      }
      if (Object.keys(fields).length) return { fields }
      return handle(item, apiError)
    } finally {
      mutation.reset()
    }
  }

  return { save, pending: computed(() => mutation.isPending.value) }
}

/** Deactivate, reactivate and delete the packages of the list (Inventory 08 §9.5). */
export function usePackageActions() {
  const { cache, handle } = usePackageErrors()
  const pendingDelete = ref<{ item: Item; package: ItemPackage } | null>(null)
  const deleteError = ref<string | null>(null)

  const mutation = useMutation({ mutationFn: (run: () => Promise<unknown>) => run(), gcTime: 0 })
  const busy = computed(() => mutation.isPending.value)

  const confirmation = computed<Confirmation | null>(() =>
    pendingDelete.value
      ? {
          title: `Excluir a embalagem ${pendingDelete.value.package.name}?`,
          body: 'Esta ação não pode ser desfeita.',
          confirmLabel: 'Excluir',
          tone: 'danger',
        }
      : null,
  )

  /** Direct: nothing is lost and one click undoes it (§9.5). */
  async function setStatus(item: Item, current: ItemPackage, isActive: boolean): Promise<PackageOutcome> {
    if (busy.value) return null
    try {
      const saved = await mutation.mutateAsync(() => inventoryService.setPackageStatus(item.id, current.id, isActive))
      cache.apply(saved as Item)
      return { notice: `Embalagem ${current.name} ${isActive ? 'reativada' : 'inativada'}.`, tone: 'success' }
    } catch (error) {
      const result = await handle(item, toApiError(error))
      return 'error' in result ? { notice: result.error, tone: 'danger' } : result.outcome
    } finally {
      mutation.reset()
    }
  }

  function requestDelete(item: Item, current: ItemPackage): void {
    if (busy.value) return
    deleteError.value = null
    pendingDelete.value = { item, package: current }
  }

  async function confirmDelete(): Promise<PackageOutcome> {
    const target = pendingDelete.value
    if (!target || busy.value) return null
    deleteError.value = null
    try {
      await mutation.mutateAsync(() => inventoryService.deletePackage(target.item.id, target.package.id))
      pendingDelete.value = null
      await cache.refresh(target.item.id)
      return { notice: `Embalagem ${target.package.name} excluída.`, tone: 'success' }
    } catch (error) {
      const result = await handle(target.item, toApiError(error))
      if ('error' in result) {
        deleteError.value = result.error // PACKAGE_IN_USE: the message in the dialog
        return null
      }
      pendingDelete.value = null
      return result.outcome
    } finally {
      mutation.reset()
    }
  }

  function cancelDelete(): void {
    if (busy.value) return
    pendingDelete.value = null
    deleteError.value = null
  }

  return {
    setStatus,
    requestDelete,
    confirmDelete,
    cancelDelete,
    deleteOpen: computed(() => pendingDelete.value !== null),
    confirmation,
    deleteError,
    busy,
  }
}
