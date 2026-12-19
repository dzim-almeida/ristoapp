<script setup lang="ts">
import { ArrowLeft, SearchX } from '@lucide/vue'
import { computed, ref, toRef } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseConfirmDialog, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import PurchaseListDataCard from '../components/PurchaseListDataCard.vue'
import PurchaseListFormBar from '../components/PurchaseListFormBar.vue'
import PurchaseListItemsCard from '../components/PurchaseListItemsCard.vue'
import PurchaseListScheduleCard from '../components/PurchaseListScheduleCard.vue'
import { useLeaveGuard } from '../composables/useLeaveGuard'
import { usePurchaseList } from '../composables/usePurchaseList'
import { usePurchaseListForm } from '../composables/usePurchaseListForm'
import { useSavePurchaseList } from '../composables/useSavePurchaseList'
import { PURCHASE_LIST_ROUTE_NAME, PURCHASE_LISTS_ROUTE_NAME } from '../route'
import type { PurchaseItemOption } from '../types'
import { formatDateTime } from '../utils'

const props = defineProps<{ listId?: string }>()

const router = useRouter()
const listId = toRef(() => props.listId)
const isNew = computed(() => props.listId === undefined)

const { query, notFound } = usePurchaseList(listId)
const detail = computed(() => query.data.value ?? null)

const form = usePurchaseListForm(detail)
const guard = useLeaveGuard(() => form.isDirty.value)
const actions = useSavePurchaseList({ listId, allowNextLeave: guard.allowNextLeave })

// The edit form waits for the list; the new one opens at once
const loading = computed(() => !isNew.value && !detail.value && !query.isError.value)
const loadFailed = computed(() => !isNew.value && query.isError.value && !notFound.value)
const loadMessage = computed(() => (query.error.value ? toApiError(query.error.value).message : ''))
const ready = computed(() => isNew.value || detail.value !== null)

const feedback = computed(() => actions.feedback.value)
const fields = computed(() => feedback.value?.fields ?? {})

// A list that does not exist has no detail to go back to
const toLists = computed(() => isNew.value || notFound.value)
const backRoute = computed(() => (toLists.value ? { name: PURCHASE_LISTS_ROUTE_NAME } : { name: PURCHASE_LIST_ROUTE_NAME, params: { listId: props.listId } }))
const backLabel = computed(() => (toLists.value ? 'Voltar para Listas de compra' : 'Voltar para a lista'))
const title = computed(() => (isNew.value ? 'Nova lista' : 'Editar lista'))
const subtitle = computed(() =>
  detail.value ? `${detail.value.name} · Atualizada por ${detail.value.updated_by_name} em ${formatDateTime(detail.value.updated_at)}` : null,
)

// --- confirmations -------------------------------------------------------------------------------
const inactivateOpen = ref(false)
const deleteOpen = ref(false)
const leaveOpen = computed({
  get: () => guard.confirmOpen.value,
  set: (open) => {
    if (!open) guard.stay()
  },
})

async function persist(): Promise<void> {
  await actions.save(form.snapshot(), form.baseline.value, detail.value?.updated_at ?? null)
}

/** Inactivating takes the list out of the calendar, so it asks first; reactivating does not (D2). */
function onSave(): void {
  if (!isNew.value && form.changeCount.value === 0) return // Enter on an untouched form
  if (!isNew.value && form.baseline.value.status === 'active' && form.values.status === 'inactive') inactivateOpen.value = true
  else void persist()
}

function confirmInactivate(): void {
  inactivateOpen.value = false
  void persist()
}

async function confirmDelete(): Promise<void> {
  if (!(await actions.remove())) return
  deleteOpen.value = false
}

// The error of the items goes away when the list of items changes (the server error of a row with its item)
function addItem(option: PurchaseItemOption): void {
  if (form.addItem(option)) actions.clearField('items')
}

function removeItem(itemId: string): void {
  form.removeItem(itemId)
  actions.clearField(`items.${itemId}`)
}

function cancel(): void {
  void router.push(backRoute.value)
}

/** Reads the list again and drops what was typed (the other person's changes win). */
async function reload(): Promise<void> {
  actions.clearFeedback()
  const result = await query.refetch()
  if (result.data) form.reseed(result.data)
}
</script>

<template>
  <section aria-labelledby="purchase-list-form-title" class="mx-auto flex max-w-5xl flex-col gap-6 pb-4">
    <header class="flex flex-col gap-1 border-b border-border/80 pb-5">
      <div class="pb-3">
        <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
        <RouterLink v-slot="{ navigate }" :to="backRoute" custom>
          <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">{{ backLabel }}</BaseButton>
        </RouterLink>
      </div>
      <h1 id="purchase-list-form-title" class="min-w-0 text-2xl font-bold tracking-tight text-text">{{ title }}</h1>
      <p v-if="subtitle" class="text-sm text-text-muted">{{ subtitle }}</p>
    </header>

    <BaseEmptyState
      v-if="notFound"
      :icon="SearchX"
      title="Lista de compra não encontrada"
      description="Ela pode ter sido excluída ou não pertencer a esta empresa."
      as="h2"
    >
      <template #actions>
        <BaseButton variant="secondary" @click="router.push({ name: PURCHASE_LISTS_ROUTE_NAME })">Voltar para Listas de compra</BaseButton>
      </template>
    </BaseEmptyState>

    <BaseAlert v-else-if="loadFailed" tone="danger" live>
      <div class="flex flex-wrap items-center gap-3">
        <span>{{ loadMessage }}</span>
        <BaseButton variant="secondary" size="sm" @click="query.refetch()">Tentar novamente</BaseButton>
      </div>
    </BaseAlert>

    <div v-else-if="loading" class="flex flex-col gap-4" aria-busy="true">
      <BaseSkeleton shape="block" height="h-40" />
      <BaseSkeleton shape="block" height="h-48" />
      <BaseSkeleton shape="block" height="h-64" />
    </div>

    <form v-else-if="ready" novalidate class="flex flex-col gap-6" @submit.prevent="onSave">
      <BaseAlert v-if="feedback?.alert" tone="danger" live>
        <div class="flex flex-wrap items-center gap-3">
          <span>{{ feedback.alert }}</span>
          <BaseButton v-if="feedback.stale" variant="secondary" size="sm" @click="reload">Recarregar e descartar minhas alterações</BaseButton>
        </div>
      </BaseAlert>

      <PurchaseListDataCard
        v-model:name="form.values.name"
        v-model:description="form.values.description"
        v-model:status="form.values.status"
        :show-status="!isNew"
        :name-error="fields.name"
        :description-error="fields.description"
        @edit-name="actions.clearField('name')"
        @edit-description="actions.clearField('description')"
      />

      <PurchaseListScheduleCard
        :frequency="form.values.frequency"
        :weekdays="form.values.weekdays"
        :month-day="form.values.monthDay"
        :starts-on="form.values.startsOn"
        :preview="form.preview.value"
        :today="form.today"
        :status="form.values.status"
        :weekdays-error="fields.weekdays"
        :month-day-error="fields.monthDay"
        :starts-on-error="fields.startsOn"
        @update:frequency="form.setFrequency"
        @update:weekdays="(days) => { form.values.weekdays = days; actions.clearField('weekdays') }"
        @update:month-day="(day) => { form.values.monthDay = day; actions.clearField('monthDay') }"
        @update:starts-on="(day) => { form.setStartsOn(day); actions.clearField('startsOn') }"
      />

      <PurchaseListItemsCard
        :items="form.values.items"
        :pending-item-ids="form.pendingItemIds.value"
        :errors="fields"
        @select="addItem"
        @remove="removeItem"
      />

      <PurchaseListFormBar
        :change-count="form.changeCount.value"
        :saving="actions.saving.value"
        :deleting="actions.deleting.value"
        :can-delete="!isNew"
        :is-new="isNew"
        @delete="deleteOpen = true"
        @cancel="cancel"
        @save="onSave"
      />
    </form>

    <BaseConfirmDialog
      v-model:open="inactivateOpen"
      title="Inativar a lista?"
      confirm-label="Inativar e salvar"
      cancel-label="Continuar editando"
      tone="neutral"
      @confirm="confirmInactivate"
    >
      <p>
        A lista sai do calendário e deixa de aparecer como "Para hoje". Os insumos e as compras feitas com ela continuam, e você pode reativá-la
        depois.
      </p>
    </BaseConfirmDialog>

    <BaseConfirmDialog
      v-model:open="deleteOpen"
      :title="`Excluir a lista ${detail?.name ?? ''}?`"
      confirm-label="Excluir lista"
      cancel-label="Continuar editando"
      tone="danger"
      :loading="actions.deleting.value"
      @confirm="confirmDelete"
    >
      <p>A lista e os insumos dela são excluídos. As compras feitas com ela continuam.</p>
      <BaseAlert v-if="actions.deleteError.value" tone="danger" class="mt-3" live>{{ actions.deleteError.value }}</BaseAlert>
    </BaseConfirmDialog>

    <BaseConfirmDialog
      v-model:open="leaveOpen"
      title="Sair sem salvar?"
      confirm-label="Sair sem salvar"
      cancel-label="Continuar editando"
      tone="neutral"
      @confirm="guard.leave"
    >
      <p>Há alterações desta lista que ainda não foram salvas. Se sair agora, elas serão perdidas.</p>
    </BaseConfirmDialog>
  </section>
</template>
