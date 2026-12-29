<script setup lang="ts">
import { Package } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, nextTick, ref, toRef, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseBadge, BaseButton, BaseSectionHeader, BaseTableFooter } from '@/shared/components'

import type { usePendingItemChanges } from '../composables/usePendingItemChanges'
import { useSupplierItems } from '../composables/useSupplierItems'
import { SUPPLIER_ITEMS_PAGE_SIZE } from '../constants'
import type { ItemOption, PendingLink, SupplierItem, SupplierItemRef } from '../types'
import { effectiveItemCount, itemsNoun } from '../utils'
import ItemSearchField from './ItemSearchField.vue'
import SupplierItemsTable from './SupplierItemsTable.vue'
import SupplierPriceDialog from './SupplierPriceDialog.vue'

const { supplierId, itemCount, supplierActive, pending, errors = {} } = defineProps<{
  supplierId: string
  /** The count of the saved supplier (the badge adds what is pending). */
  itemCount: number
  /** The Situação of the form, not the saved one (D6). */
  supplierActive: boolean
  pending: ReturnType<typeof usePendingItemChanges>
  /** Errors of the save by item id. */
  errors?: Record<string, string>
}>()

const phone = useMediaQuery('(max-width: 639px)')
const page = ref(1)
const idRef = toRef(() => supplierId)
const items = useSupplierItems(idRef, page)

const pageData = computed(() => items.data.value)
const loadError = computed(() => (items.error.value ? toApiError(items.error.value).message : null))
const total = computed(() => effectiveItemCount(itemCount, pending.changes.value))
const announcement = ref('')

// Pending prices of the saved rows, by item id
const priceChanges = computed(() =>
  Object.fromEntries(pending.changes.value.setPrice.map((change) => [change.itemId, change.price])),
)
const unlinks = computed(() => pending.changes.value.unlink.map((change) => change.itemId))
const newLinks = computed<PendingLink[]>(() => (page.value === 1 ? pending.changes.value.link : []))
const pendingLinkIds = computed(() => pending.changes.value.link.map((link) => link.item.id))

// The page asked is past the end (the last row of the last page was unlinked and saved)
watch(pageData, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && page.value > totalPages) page.value = totalPages
})

// An error of a row on another page takes the user to that page (D7); new rows are always on page 1
watch(
  () => errors,
  async (next) => {
    const firstId = Object.keys(next)[0]
    if (!firstId) return
    const change = pending.changes.value
    const target =
      change.setPrice.find((entry) => entry.itemId === firstId)?.page ??
      change.unlink.find((entry) => entry.itemId === firstId)?.page ??
      1
    page.value = target
    await nextTick()
    document.querySelector<HTMLElement>('[data-part="supplier-items"] [role="alert"]')?.scrollIntoView?.({ block: 'center' })
  },
)

// --- the price dialog -------------------------------------------------------------------------
type DialogState =
  | { mode: 'link'; item: SupplierItemRef; price: string | null }
  | { mode: 'edit'; item: SupplierItemRef; price: string | null; target: { itemId: string; serverPrice: string | null } }

const dialog = ref<DialogState | null>(null)
const dialogOpen = computed({
  get: () => dialog.value !== null,
  set: (open) => {
    if (!open) dialog.value = null
  },
})

function onSelect(option: ItemOption): void {
  dialog.value = { mode: 'link', item: option.item, price: null }
}

function onEditPrice(target: { kind: 'new'; link: PendingLink } | { kind: 'saved'; row: SupplierItem }): void {
  if (target.kind === 'new') {
    dialog.value = {
      mode: 'edit',
      item: target.link.item,
      price: target.link.price,
      target: { itemId: target.link.item.id, serverPrice: null },
    }
    return
  }
  const { row } = target
  const changed = pending.changes.value.setPrice.find((entry) => entry.itemId === row.item.id)
  dialog.value = {
    mode: 'edit',
    item: row.item,
    price: changed ? changed.price : row.price,
    target: { itemId: row.item.id, serverPrice: row.price },
  }
}

function onConfirm(price: string | null): void {
  const state = dialog.value
  if (!state) return
  if (state.mode === 'link') {
    if (pending.linkItem(state.item, price)) {
      // The new row shows on page 1, before the saved ones (D5)
      page.value = 1
      announcement.value = `${state.item.name} será vinculado ao salvar.`
    }
    return
  }
  pending.setPrice(state.target, price, page.value)
}

function onUnlink(row: SupplierItem): void {
  pending.unlink(row.item.id, page.value)
}
</script>

<template>
  <section aria-labelledby="supplier-items-title" data-part="supplier-items" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <div class="flex flex-col gap-4 p-6">
      <BaseSectionHeader
        id="supplier-items-title"
        title="Insumos e preços"
        description="Preço na unidade de exibição do insumo. Entradas com este fornecedor também atualizam o preço."
        :icon="Package"
      >
        <template #aside>
          <BaseBadge size="md" aria-live="polite">{{ total }} {{ itemsNoun(total) }}</BaseBadge>
        </template>
      </BaseSectionHeader>
      <ItemSearchField
        :supplier-id="supplierId"
        :supplier-active="supplierActive"
        :at-operation-limit="pending.atLimit.value"
        :pending-link-ids="pendingLinkIds"
        @select="onSelect"
      />
      <p class="sr-only" role="status" aria-live="polite">{{ announcement }}</p>
    </div>

    <BaseAlert v-if="loadError" tone="danger" live class="mx-6 mb-6">
      <div class="flex flex-wrap items-center gap-3">
        <span>{{ loadError }}</span>
        <BaseButton variant="secondary" size="sm" @click="items.refetch()">Tentar novamente</BaseButton>
      </div>
    </BaseAlert>
    <template v-else>
      <SupplierItemsTable
        :rows="pageData?.data ?? []"
        :new-links="newLinks"
        :price-changes="priceChanges"
        :unlinks="unlinks"
        :errors="errors"
        :loading="items.isPending.value"
        :busy="items.isPlaceholderData.value"
        :phone="phone"
        :limited="pending.atLimit.value"
        @edit-price="onEditPrice"
        @unlink="onUnlink"
        @undo-unlink="pending.undoUnlink($event.item.id)"
        @remove-link="pending.removeLink($event.item.id)"
      />
      <BaseTableFooter
        v-if="pageData"
        :page="page"
        :page-size="SUPPLIER_ITEMS_PAGE_SIZE"
        :count="pageData.data.length"
        :total="pageData.meta.total_items"
        :noun="itemsNoun"
        @update:page="page = $event"
      />
    </template>

    <SupplierPriceDialog
      v-if="dialog"
      v-model:open="dialogOpen"
      :mode="dialog.mode"
      :item="dialog.item"
      :price="dialog.price"
      @confirm="onConfirm"
    />
  </section>
</template>
