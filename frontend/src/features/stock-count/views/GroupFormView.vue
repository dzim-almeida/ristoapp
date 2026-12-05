<script setup lang="ts">
import { ArrowLeft, RefreshCw, SearchX } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { onBeforeRouteLeave, RouterLink, useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseConfirmDialog, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import AddItemsDialog from '../components/AddItemsDialog.vue'
import GroupFormFields from '../components/GroupFormFields.vue'
import OrderedItemsList from '../components/OrderedItemsList.vue'
import { useGroup } from '../composables/useGroup'
import { fromGroup, fromItemOption, groupFormDefaults, useGroupForm } from '../composables/useGroupForm'
import { useSaveGroup } from '../composables/useSaveGroup'
import { GROUPS_ROUTE_NAME } from '../constants'
import type { GroupFormItem, GroupFormValues, ItemOption } from '../types'
import { formatDate } from '../utils'

const route = useRoute()
const router = useRouter()

const groupId = computed(() => (typeof route.params.groupId === 'string' ? route.params.groupId : null))
const editing = computed(() => groupId.value !== null)
const detail = useGroup(groupId)
const original = computed(() => detail.data.value ?? null)
const saving = useSaveGroup()

// Leaving after a save, or after "Descartar", goes without the question
const leaving = ref(false)

const form = useGroupForm(async (values) => {
  leaving.value = true
  if (!(await saving.save(values, original.value))) leaving.value = false
})
const values = form.useStore((state) => state.values)
const fieldMeta = form.useStore((state) => state.fieldMeta)
const submitted = computed(() => form.useStore((state) => state.submissionAttempts).value > 0)

// What was loaded: the form is "changed" when it differs from it (§9.6)
const baseline = ref(JSON.stringify(groupFormDefaults()))
watch(
  () => detail.data.value,
  (group) => {
    if (!group) return
    const loaded = fromGroup(group)
    form.reset(loaded)
    baseline.value = JSON.stringify(loaded)
  },
  { immediate: true },
)
const dirty = computed(() => JSON.stringify(values.value) !== baseline.value)

function set<K extends keyof GroupFormValues>(field: K, value: GroupFormValues[K]): void {
  form.setFieldValue(field, value as never)
}

/** The message of a field: the server's first, then the schema's once blurred or after a submit. */
function message(field: 'name' | 'description'): string | undefined {
  if (field === 'name' && saving.nameError.value) return saving.nameError.value
  const meta = fieldMeta.value[field]
  if (!meta || (!meta.isBlurred && !submitted.value)) return undefined
  const first = meta.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

/** The fields are not form.Field components: the blur is marked by hand (frontend rules §4). */
function blur(field: 'name' | 'description'): void {
  form.setFieldMeta(field, (meta) => ({ ...meta, isBlurred: true, isTouched: true }))
}

// A new name drops the "name taken" error of the server
watch(
  () => values.value.name,
  () => {
    saving.nameError.value = null
  },
)

const items = computed<GroupFormItem[]>({
  get: () => values.value.items as GroupFormItem[],
  set: (next) => set('items', next),
})
const hasInactive = computed(() => items.value.some((item) => !item.isActive))
const blocked = computed(() => items.value.length === 0 || hasInactive.value || saving.saving.value || (editing.value && detail.isPending.value))

// The server found an inactive item (it became inactive meanwhile): mark it (§10)
watch(saving.inactiveItemName, (name) => {
  if (name) items.value = items.value.map((item) => (item.name === name ? { ...item, isActive: false } : item))
})

// An item changed or left the stock: the list is read again from the server (§6)
watch(saving.reloadItems, async () => {
  if (!editing.value) return
  const { data } = await detail.refetch()
  if (data) items.value = fromGroup(data).items as GroupFormItem[]
})

// --- adding items ----------------------------------------------------------------------------------
const addOpen = ref(false)
function addItems(chosen: ItemOption[]): void {
  items.value = [...items.value, ...chosen.map(fromItemOption)]
}

function submit(): void {
  void form.handleSubmit()
}

// --- leaving with changes ------------------------------------------------------------------------------
const confirmLeave = ref(false)
const pendingRoute = ref<RouteLocationRaw | null>(null)

onBeforeRouteLeave((to) => {
  if (leaving.value || !dirty.value) return true
  pendingRoute.value = to.fullPath
  confirmLeave.value = true
  return false
})

function discard(): void {
  leaving.value = true
  confirmLeave.value = false
  if (pendingRoute.value) void router.push(pendingRoute.value)
}

const notFound = computed(
  () => saving.notFound.value || (detail.isError.value && toApiError(detail.error.value).code === 'GROUP_NOT_FOUND'),
)
const loadFailed = computed(() => detail.isError.value && !notFound.value)
const selectedText = computed(() => `${items.value.length} ${items.value.length === 1 ? 'insumo selecionado' : 'insumos selecionados'}`)
</script>

<template>
  <section aria-labelledby="group-form-title" class="flex flex-col gap-6 pb-28 sm:pb-0">
    <RouterLink
      :to="saving.backRoute()"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Grupos de Insumos
    </RouterLink>

    <BaseEmptyState
      v-if="notFound"
      title="Grupo não encontrado"
      description="O grupo pode ter sido removido do endereço ou não pertence a este restaurante."
      :icon="SearchX"
    >
      <template #actions>
        <BaseButton variant="secondary" @click="router.push({ name: GROUPS_ROUTE_NAME })">Voltar para Grupos de Insumos</BaseButton>
      </template>
    </BaseEmptyState>

    <template v-else>
      <header>
        <h1 id="group-form-title" class="text-2xl font-bold tracking-tight text-text">
          {{ editing ? 'Editar Grupo de Insumos' : 'Criar Grupo de Insumos' }}
        </h1>
        <p class="mt-1 text-sm text-text-muted">Agrupe insumos por local ou tipo e defina a ordem em que serão contados.</p>
        <p v-if="original" data-part="last-change" class="mt-1 text-xs text-text-muted">
          Última alteração por {{ original.last_changed_by_name }} em {{ formatDate(original.updated_at) }}.
        </p>
      </header>

      <BaseAlert v-if="loadFailed" tone="danger" title="Não foi possível carregar o grupo" live>
        Verifique sua conexão e tente novamente.
        <template #actions>
          <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="detail.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseAlert>
      <BaseAlert v-if="saving.alert.value" tone="danger" live>{{ saving.alert.value }}</BaseAlert>
      <!-- The network block of frame 11: the form stays filled -->
      <BaseAlert v-if="saving.saveFailed.value" tone="danger" title="Erro ao salvar" live>
        Não foi possível salvar. Verifique sua conexão e tente novamente.
        <template #actions>
          <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="submit">Tentar novamente</BaseButton>
        </template>
      </BaseAlert>

      <div v-if="editing && detail.isPending.value" class="flex flex-col gap-4" aria-busy="true">
        <BaseSkeleton width="w-full" height="h-48" />
        <BaseSkeleton width="w-full" height="h-64" />
      </div>
      <form v-else novalidate class="flex flex-col gap-6" @submit.prevent="submit">
        <div class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
          <GroupFormFields
            :name="values.name"
            :description="values.description"
            :name-error="message('name')"
            :description-error="message('description')"
            :routines="original?.routines ?? []"
            @update:name="set('name', $event)"
            @update:description="set('description', $event)"
            @blur-name="blur('name')"
            @blur-description="blur('description')"
          />
        </div>
        <div class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
          <OrderedItemsList v-model="items" :invalid="submitted && items.length === 0" @add="addOpen = true" />
        </div>

        <!-- At the end of the form (frame 5); fixed at the bottom with full-width buttons on phones (frame 13) -->
        <div
          data-part="form-actions"
          class="fixed inset-x-0 bottom-0 z-10 flex flex-wrap items-center justify-between gap-3 border-t border-border bg-surface/95 px-4 py-3 backdrop-blur sm:static sm:border-0 sm:bg-transparent sm:p-0 sm:backdrop-blur-none"
        >
          <BaseButton variant="secondary" class="flex-1 sm:flex-none" @click="router.push(saving.backRoute())">Cancelar</BaseButton>
          <span data-part="selected-count" class="order-first w-full text-sm text-text-muted sm:order-none sm:w-auto">{{ selectedText }}</span>
          <BaseButton type="submit" class="flex-1 sm:flex-none" :loading="saving.saving.value" :disabled="blocked">
            {{ editing ? 'Salvar alterações' : 'Salvar grupo' }}
          </BaseButton>
        </div>
      </form>
    </template>

    <AddItemsDialog v-model:open="addOpen" :group-name="values.name" :existing-ids="items.map((item) => item.id)" @add="addItems" />
    <BaseConfirmDialog
      v-model:open="confirmLeave"
      title="Descartar as alterações?"
      confirm-label="Descartar"
      cancel-label="Continuar editando"
      tone="danger"
      @confirm="discard"
    >
      O que você mudou neste grupo ainda não foi salvo.
    </BaseConfirmDialog>
  </section>
</template>
