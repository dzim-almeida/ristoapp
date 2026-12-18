<script setup lang="ts">
import { ArrowLeft, SearchX } from '@lucide/vue'
import { computed, onMounted, ref, useTemplateRef } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseBadge, BaseButton, BaseConfirmDialog, BaseEmptyState, BaseSkeleton } from '@/shared/components'
import { SUPPLIERS_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

import SupplierEditForm from '../components/SupplierEditForm.vue'
import { useLeaveGuard } from '../composables/useLeaveGuard'
import { useNotice } from '../composables/useNotice'
import { useSaveSupplier } from '../composables/useSaveSupplier'
import { useSupplier } from '../composables/useSupplier'
import { SUPPLIER_CREATED_NOTICE, SUPPLIER_SAVED_NOTICE } from '../constants'
import type { SaveFeedback, SupplierEditValues } from '../types'
import { formatDate } from '../utils'

const props = defineProps<{ supplierId: string }>()

const router = useRouter()
const supplierId = computed(() => props.supplierId)
const query = useSupplier(supplierId)
const saving = useSaveSupplier(supplierId)
const { notice, noticeTone, announce } = useNotice()

const form = useTemplateRef<InstanceType<typeof SupplierEditForm>>('form')
const dirty = ref(false)
const feedback = ref<SaveFeedback | null>(null)
const guard = useLeaveGuard(() => dirty.value)

const supplier = computed(() => query.data.value ?? null)
// An id that is not a UUID answers 422 or 404: both are "not found" (§5)
const notFound = computed(() => {
  if (feedback.value?.notFound) return true
  if (!query.isError.value) return false
  const code = toApiError(query.error.value).code
  return code === 'SUPPLIER_NOT_FOUND' || code === 'VALIDATION_ERROR'
})
const loadFailed = computed(() => query.isError.value && !notFound.value)
const loadMessage = computed(() => (query.error.value ? toApiError(query.error.value).message : ''))

// Coming from the registration: the notice shows once, and the state is cleared (§9.4)
onMounted(() => {
  if (history.state?.created) {
    announce(SUPPLIER_CREATED_NOTICE)
    history.replaceState({ ...history.state, created: undefined }, '')
  }
})

// --- save ----------------------------------------------------------------------------------
const inactivating = ref<{ values: SupplierEditValues; baseline: SupplierEditValues } | null>(null)

function onSubmit(values: SupplierEditValues, baseline: SupplierEditValues): void {
  // Reactivating does not ask; inactivating does (D7)
  if (baseline.is_active && !values.is_active) {
    inactivating.value = { values, baseline }
    return
  }
  void save(values, baseline)
}

async function save(values: SupplierEditValues, baseline: SupplierEditValues): Promise<void> {
  const token = supplier.value?.updated_at
  if (!token) return
  feedback.value = null
  const result = await saving.save(values, baseline, token)
  if (result.feedback) {
    feedback.value = result.feedback
    return
  }
  if (result.supplier) {
    form.value?.reseed(result.supplier)
    announce(SUPPLIER_SAVED_NOTICE)
  }
}

function confirmInactivation(): void {
  const pending = inactivating.value
  inactivating.value = null
  if (pending) void save(pending.values, pending.baseline)
}

const inactivationOpen = computed({
  get: () => inactivating.value !== null,
  set: (open) => {
    if (!open) inactivating.value = null
  },
})

// --- discard and reload ----------------------------------------------------------------------
const discardOpen = ref(false)

function discardChanges(): void {
  form.value?.discard()
  feedback.value = null
  discardOpen.value = false
}

async function reload(): Promise<void> {
  const result = await query.refetch()
  if (result.data) {
    form.value?.reseed(result.data)
    feedback.value = null
  }
}

const leaveOpen = computed({
  get: () => guard.confirmOpen.value,
  set: (open) => {
    if (!open) guard.stay()
  },
})

function backToList(): void {
  void router.push({ name: SUPPLIERS_ROUTE_NAME })
}
</script>

<template>
  <section aria-labelledby="supplier-edit-title" class="mx-auto flex max-w-4xl flex-col gap-6 pb-4">
    <header class="flex flex-col gap-1 border-b border-border/80 pb-5">
      <div class="pb-3">
        <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
        <RouterLink v-slot="{ navigate }" :to="{ name: SUPPLIERS_ROUTE_NAME }" custom>
          <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Fornecedores</BaseButton>
        </RouterLink>
      </div>

      <template v-if="supplier">
        <div class="flex flex-wrap items-center gap-3">
          <h1 id="supplier-edit-title" class="min-w-0 text-2xl font-bold tracking-tight text-text">{{ supplier.name }}</h1>
          <BaseBadge :tone="supplier.is_active ? 'success' : 'neutral'" dot>{{ supplier.is_active ? 'Ativo' : 'Inativo' }}</BaseBadge>
        </div>
        <p class="text-sm text-text-muted">
          Cadastrado em {{ formatDate(supplier.created_at) }} · Atualizado em {{ formatDate(supplier.updated_at) }}
        </p>
      </template>
      <h1 v-else id="supplier-edit-title" class="text-2xl font-bold tracking-tight text-text">
        {{ notFound ? 'Fornecedor não encontrado' : 'Fornecedor' }}
      </h1>
    </header>

    <!-- Floats over the bottom of the screen; it clears itself after a few seconds (useNotice) -->
    <div v-if="notice" class="pointer-events-none fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md">
      <BaseAlert class="pointer-events-auto shadow-popover" :tone="noticeTone" live>{{ notice }}</BaseAlert>
    </div>

    <BaseEmptyState
      v-if="notFound"
      :icon="SearchX"
      title="Fornecedor não encontrado"
      description="Ele pode ter sido removido ou não pertencer a esta empresa."
      as="h2"
    >
      <template #actions>
        <BaseButton variant="secondary" @click="backToList">Voltar para Fornecedores</BaseButton>
      </template>
    </BaseEmptyState>

    <BaseAlert v-else-if="loadFailed" tone="danger" live>
      <div class="flex flex-wrap items-center gap-3">
        <span>{{ loadMessage }}</span>
        <BaseButton variant="secondary" size="sm" @click="query.refetch()">Tentar novamente</BaseButton>
      </div>
    </BaseAlert>

    <div v-else-if="!supplier" class="flex flex-col gap-4" aria-busy="true">
      <BaseSkeleton class="h-48 w-full rounded-2xl" />
      <BaseSkeleton class="h-64 w-full rounded-2xl" />
    </div>

    <SupplierEditForm
      v-else
      ref="form"
      :supplier="supplier"
      :feedback="feedback"
      :saving="saving.isPending.value"
      @submit="onSubmit"
      @discard="discardOpen = true"
      @reload="reload"
      @dirty-change="dirty = $event"
    />

    <BaseConfirmDialog
      v-model:open="inactivationOpen"
      :title="`Inativar ${supplier?.name ?? ''}?`"
      confirm-label="Inativar e salvar"
      tone="danger"
      @confirm="confirmInactivation"
    >
      <p>Fornecedor inativo não aparece em novos vínculos nem em novas entradas. O histórico continua.</p>
    </BaseConfirmDialog>

    <BaseConfirmDialog
      v-model:open="discardOpen"
      title="Descartar as alterações?"
      confirm-label="Descartar"
      tone="neutral"
      @confirm="discardChanges"
    >
      <p>Os dados voltam ao último estado salvo.</p>
    </BaseConfirmDialog>

    <BaseConfirmDialog
      v-model:open="leaveOpen"
      title="Sair sem salvar?"
      confirm-label="Sair sem salvar"
      cancel-label="Continuar editando"
      tone="neutral"
      @confirm="guard.leave"
    >
      <p>Há alterações deste fornecedor que ainda não foram salvas. Se sair agora, elas serão perdidas.</p>
    </BaseConfirmDialog>
  </section>
</template>
