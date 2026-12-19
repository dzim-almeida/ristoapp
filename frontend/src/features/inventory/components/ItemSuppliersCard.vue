<script setup lang="ts">
import { Plus, Store } from '@lucide/vue'
import { computed, nextTick, ref, useId, useTemplateRef } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseCard, BaseConfirmDialog, BaseSectionHeader, BaseSkeleton } from '@/shared/components'

import { useItemSupplierActions, type SupplierResult } from '../composables/useItemSupplierActions'
import { useItemSuppliers } from '../composables/useItemSuppliers'
import { ITEM_SUPPLIERS_LOAD_ERROR, SUPPLIERS_PER_ITEM_MAX, UNIT_LABELS } from '../constants'
import type { Item, ItemSupplier } from '../types'
import { supplierCountText } from '../utils'
import ItemSupplierRow from './ItemSupplierRow.vue'
import LinkSupplierDialog from './LinkSupplierDialog.vue'
import SupplierPriceDialog from './SupplierPriceDialog.vue'

const { item } = defineProps<{ item: Item }>()

// The page shows the notice (its floating alert, as the packages)
const emit = defineEmits<{ notice: [message: string, tone: 'success' | 'danger'] }>()

const itemId = computed(() => item.id)
const { query, suppliers } = useItemSuppliers(itemId, computed(() => item.kind === 'raw'))
const actions = useItemSupplierActions()

const titleId = `item-suppliers-title-${useId()}`
const hintId = useId()
const addButton = useTemplateRef<HTMLButtonElement>('addButton')

const linkOpen = ref(false)
const priceOpen = ref(false)
const editing = ref<ItemSupplier | null>(null)

const loading = computed(() => query.isPending.value)
const failed = computed(() => query.isError.value)
const loadError = computed(() => (query.error.value ? toApiError(query.error.value).message || ITEM_SUPPLIERS_LOAD_ERROR : null))
const full = computed(() => suppliers.value.length >= SUPPLIERS_PER_ITEM_MAX)
const linkedIds = computed(() => suppliers.value.map((row) => row.supplier.id))

/** Why "Vincular fornecedor" is off, when there is something to say. */
const hint = computed(() => {
  if (!item.is_active) return 'Reative o insumo para vincular fornecedores.'
  if (full.value) return 'Limite de 20 fornecedores por insumo atingido.'
  return null
})
const addDisabled = computed(() => loading.value || failed.value || actions.busy.value || hint.value !== null)

const unlinkOpen = computed({
  get: () => actions.confirmation.value !== null,
  set: (open) => {
    if (!open) actions.cancel()
  },
})

function tell(result: Extract<SupplierResult, { outcome: unknown }>): void {
  if (result.outcome) emit('notice', result.outcome.notice, result.outcome.tone)
}

// The dialog gives the focus back to what opened it while it unmounts; this runs after that
const FOCUS_DELAY_MS = 50
const afterDialogCloses = async (): Promise<void> => {
  await nextTick()
  await new Promise((resolve) => setTimeout(resolve, FOCUS_DELAY_MS))
}

async function focusAdd(): Promise<void> {
  await afterDialogCloses()
  addButton.value?.focus()
}

async function focusEdit(row: ItemSupplier | null): Promise<void> {
  await afterDialogCloses()
  const button = row ? document.querySelector<HTMLElement>(`[aria-label="Editar preço de ${row.supplier.name}"]`) : null
  ;(button ?? addButton.value)?.focus()
}

async function onLinked(result: Extract<SupplierResult, { outcome: unknown }>): Promise<void> {
  tell(result)
  await focusAdd()
}

async function onPriceSaved(result: Extract<SupplierResult, { outcome: unknown }>): Promise<void> {
  tell(result)
  await focusEdit(editing.value)
}

async function confirmUnlink(): Promise<void> {
  const outcome = await actions.confirm()
  if (outcome) emit('notice', outcome.notice, outcome.tone)
  await focusAdd()
}

function openPrice(row: ItemSupplier): void {
  editing.value = row
  priceOpen.value = true
}
</script>

<template>
  <BaseCard size="lg" as="div">
    <section class="flex flex-col gap-5" :aria-labelledby="titleId">
      <BaseSectionHeader
        :id="titleId"
        title="Fornecedores"
        :description="`Preço por ${UNIT_LABELS[item.unit]} de exibição do insumo. Entradas com fornecedor também atualizam o preço.`"
        :icon="Store"
      />

      <div class="flex items-center justify-between">
        <p class="text-xs font-semibold tracking-wider text-text-body uppercase">Fornecedores vinculados</p>
        <p v-if="!loading && !failed" class="text-xs text-text-muted">{{ supplierCountText(suppliers.length) }}</p>
      </div>

      <div v-if="loading" class="flex flex-col gap-3" aria-busy="true" data-part="suppliers-loading">
        <BaseSkeleton v-for="index in 3" :key="index" width="w-full" height="h-16" />
      </div>
      <div v-else-if="failed" class="flex flex-col items-start gap-3">
        <BaseAlert tone="danger" live class="w-full">{{ loadError }}</BaseAlert>
        <BaseButton variant="secondary" size="sm" @click="query.refetch()">Tentar novamente</BaseButton>
      </div>
      <div v-else-if="suppliers.length === 0" data-part="suppliers-empty" class="text-sm text-text-muted">
        <p class="font-medium text-text-body">Nenhum fornecedor vinculado.</p>
        <p>Vincule um fornecedor para guardar o preço dele e usá-lo nas Entradas e nas compras.</p>
      </div>
      <ul v-else class="flex flex-col gap-3">
        <ItemSupplierRow
          v-for="row in suppliers"
          :key="row.supplier.id"
          :row="row"
          :disabled="actions.busy.value"
          @edit="openPrice(row)"
          @remove="actions.request(item, row)"
        />
      </ul>

      <div class="flex flex-col gap-1.5">
        <!-- Dashed "add" button, as the packages -->
        <button
          ref="addButton"
          type="button"
          :disabled="addDisabled"
          :aria-describedby="hint ? hintId : undefined"
          class="flex h-11 items-center justify-center gap-2 rounded-xl border border-dashed border-border-strong text-sm font-semibold text-text-body transition-colors hover:border-primary hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-60"
          @click="linkOpen = true"
        >
          <Plus class="size-4" aria-hidden="true" />
          Vincular fornecedor
        </button>
        <p v-if="hint" :id="hintId" data-part="suppliers-hint" class="text-xs text-text-muted">{{ hint }}</p>
      </div>
    </section>

    <LinkSupplierDialog
      v-model:open="linkOpen"
      :item="item"
      :linked-ids="linkedIds"
      :busy="actions.busy.value"
      :submit="(supplierId, price) => actions.link(item, supplierId, price)"
      @done="onLinked"
    />
    <SupplierPriceDialog
      v-model:open="priceOpen"
      :row="editing"
      :item-name="item.name"
      :busy="actions.busy.value"
      :submit="(price) => actions.setPrice(item, editing as ItemSupplier, price)"
      @done="onPriceSaved"
    />
    <BaseConfirmDialog
      v-model:open="unlinkOpen"
      :title="actions.confirmation.value?.title ?? ''"
      :confirm-label="actions.confirmation.value?.confirmLabel ?? ''"
      :tone="actions.confirmation.value?.tone"
      :loading="actions.busy.value"
      @confirm="confirmUnlink"
    >
      <p>{{ actions.confirmation.value?.body }}</p>
      <BaseAlert v-if="actions.dialogError.value" tone="danger" live class="mt-4">{{ actions.dialogError.value }}</BaseAlert>
    </BaseConfirmDialog>
  </BaseCard>
</template>
