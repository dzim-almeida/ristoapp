<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, nextTick, ref, toRef, watch } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseButton, BaseConfirmDialog } from '@/shared/components'

import { useLeaveGuard } from '../composables/useLeaveGuard'
import { usePurchaseDraftForm } from '../composables/usePurchaseDraftForm'
import { useSavePurchaseDraft } from '../composables/useSavePurchaseDraft'
import { FROM_LIST_CODE, FROM_LIST_UNSAVED } from '../constants'
import { PURCHASES_LIST_ROUTE_NAME } from '../route'
import type { DraftLine, ItemSupplier, Purchase, PurchaseDraftValues, PurchaseItemOption } from '../types'
import { formatDate, formatDateTime, lineFromOption } from '../utils'
import PurchaseDataCard from './PurchaseDataCard.vue'
import PurchaseDraftBar from './PurchaseDraftBar.vue'
import PurchaseItemsCard from './PurchaseItemsCard.vue'
import RecommendationsCard from './RecommendationsCard.vue'
import PurchaseStatusBadge from './PurchaseStatusBadge.vue'

const {
  purchase = null,
  seed = null,
  sourceList = null,
} = defineProps<{
  purchase?: Purchase | null
  /** The values a purchase made from a list starts with (Purchasing 17); the form is dirty from the start. */
  seed?: PurchaseDraftValues | null
  /** The list of origin of a purchase not saved yet; once saved, the origin is the `source_list` of the purchase. */
  sourceList?: { id: string | null; name: string } | null
}>()

const emit = defineEmits<{ notice: [message: string]; reload: [] }>()

defineSlots<{
  /** Between the two cards: the "Sugestão de Compras" of Purchasing 07. */
  recommendations?: (props: { addLine: (line: DraftLine) => boolean; lines: DraftLine[] }) => unknown
}>()

const phone = useMediaQuery('(max-width: 639px)')
const purchaseRef = toRef(() => purchase)
const form = usePurchaseDraftForm(purchaseRef, toRef(() => seed))
/** Sent on the first POST only; becomes null when the list is deleted while the purchase is open (D6). */
const sourceListId = ref<string | null>(sourceList?.id ?? null)
const guard = useLeaveGuard(() => form.isDirty.value)
const actions = useSavePurchaseDraft({
  purchase: purchaseRef,
  form,
  allowNextLeave: guard.allowNextLeave,
  announce: (message) => emit('notice', message),
  sourceListId,
})

const feedback = computed(() => actions.feedback.value)
const fields = computed(() => feedback.value?.fields ?? {})

const subtitle = computed(() => {
  if (!purchase) return sourceList ? FROM_LIST_UNSAVED(sourceList.name) : 'Ainda não salva'
  const origin = purchase.source_list ? FROM_LIST_CODE(purchase.code, purchase.source_list.name) : purchase.code
  return `${origin} · Criada por ${purchase.created_by_name} em ${formatDate(purchase.created_at)} · Salva às ${formatDateTime(purchase.updated_at).split(' às ')[1]}`
})

// --- confirmations -------------------------------------------------------------------------------
const placeOpen = ref(false)
const discardOpen = ref(false)
const leaveOpen = computed({
  get: () => guard.confirmOpen.value,
  set: (open) => {
    if (!open) guard.stay()
  },
})

function onDiscard(): void {
  if (purchase) discardOpen.value = true
  else void actions.discard()
}

// A refused save leads the eye to the first field with an error, in the order of the screen
watch(fields, async (current) => {
  const paths = Object.keys(current)
  if (paths.length === 0) return
  await nextTick()
  let target: Element | null = null
  if (current.name) target = document.querySelector('input[name="purchase-name"]')
  else if (current.description) target = document.querySelector('textarea[name="purchase-description"]')
  else {
    const first = paths.filter((path) => path.startsWith('lines.')).sort()[0]
    const index = first ? Number(first.split('.')[1]) : -1
    const key = form.lines.value[index]?.key
    target = key ? document.querySelector(`[data-key="${key}"] input`) : null
  }
  ;(target as HTMLElement | null)?.focus()
})

/** The new line opens at once and the eye goes to its quantity (Purchasing 06 §9.5, 07 §9.1). */
async function addAndFocus(line: DraftLine): Promise<void> {
  if (!form.addLine(line)) return
  await nextTick()
  document.querySelector<HTMLElement>(`[data-key="${line.key}"] input[name^="quantity-"]`)?.focus()
}

function addFromSearch(option: PurchaseItemOption): void {
  void addAndFocus(lineFromOption(option))
}

function includeLine(line: DraftLine): void {
  void addAndFocus(line)
}

function patchLine(key: string, patch: Partial<DraftLine>): void {
  form.updateLine(key, patch)
  const index = form.lines.value.findIndex((line) => line.key === key)
  for (const field of Object.keys(patch)) actions.clearField(`lines.${index}.${field === 'measure' ? 'measure' : field}`)
}

function setSupplier(key: string, supplier: ItemSupplier | null): void {
  form.setSupplier(key, supplier)
  actions.clearField(`lines.${form.lines.value.findIndex((line) => line.key === key)}.supplierId`)
}

function reload(): void {
  actions.clearFeedback()
  emit('reload')
}

defineExpose({ reseed: form.reseed, addLine: form.addLine, isDirty: form.isDirty })
</script>

<template>
  <section aria-labelledby="purchase-title" class="mx-auto flex max-w-5xl flex-col gap-6 pb-4">
    <header class="flex flex-col gap-1 border-b border-border/80 pb-5">
      <div class="pb-3">
        <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
        <RouterLink v-slot="{ navigate }" :to="{ name: PURCHASES_LIST_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Compras</BaseButton>
        </RouterLink>
      </div>
      <div class="flex flex-wrap items-center gap-3">
        <h1 id="purchase-title" class="min-w-0 text-2xl font-bold tracking-tight text-text">Nova compra</h1>
        <PurchaseStatusBadge :purchase="{ status: 'draft', receiving: false }" />
      </div>
      <p class="text-sm text-text-muted">{{ subtitle }}</p>
    </header>

    <BaseAlert v-if="feedback?.alert" tone="danger" live>
      <div class="flex flex-wrap items-center gap-3">
        <span>{{ feedback.alert }}</span>
        <BaseButton v-if="feedback.stale" variant="secondary" size="sm" @click="reload">Recarregar e descartar minhas alterações</BaseButton>
      </div>
    </BaseAlert>

    <PurchaseDataCard
      v-model:name="form.values.name"
      v-model:description="form.values.description"
      :name-error="fields.name"
      :description-error="fields.description"
      @edit-name="actions.clearField('name')"
      @edit-description="actions.clearField('description')"
    />

    <slot name="recommendations" :add-line="form.addLine" :lines="form.lines.value">
      <RecommendationsCard :line-item-ids="form.lines.value.map((line) => line.key)" :phone="phone" @include="includeLine" />
    </slot>

    <PurchaseItemsCard
      :lines="form.lines.value"
      :open-key="form.openKey.value"
      :errors="fields"
      :phone="phone"
      @select="addFromSearch"
      @toggle="form.toggle"
      @remove="form.removeLine"
      @update="patchLine"
      @set-supplier="setSupplier"
    />

    <PurchaseDraftBar
      :change-count="form.changeCount.value"
      :saving="actions.saving.value"
      :saved="purchase !== null"
      :has-lines="form.lines.value.length > 0"
      @discard="onDiscard"
      @save="actions.save"
      @place="placeOpen = true"
    />

    <BaseConfirmDialog
      v-model:open="placeOpen"
      title="Fazer a compra?"
      confirm-label="Fazer compra"
      cancel-label="Continuar editando"
      tone="neutral"
      @confirm="actions.place"
    >
      <p>Depois de feita, os insumos, as quantidades e os fornecedores não mudam mais. A compra passa a aguardar as entregas.</p>
    </BaseConfirmDialog>

    <BaseConfirmDialog
      v-model:open="discardOpen"
      title="Descartar o rascunho?"
      confirm-label="Descartar rascunho"
      cancel-label="Continuar editando"
      tone="danger"
      @confirm="actions.discard"
    >
      <p>O rascunho {{ purchase?.code }} é apagado e não pode ser recuperado.</p>
    </BaseConfirmDialog>

    <BaseConfirmDialog
      v-model:open="leaveOpen"
      title="Sair sem salvar?"
      confirm-label="Sair sem salvar"
      cancel-label="Continuar editando"
      tone="neutral"
      @confirm="guard.leave"
    >
      <p>Há alterações desta compra que ainda não foram salvas. Se sair agora, elas serão perdidas.</p>
    </BaseConfirmDialog>
  </section>
</template>
