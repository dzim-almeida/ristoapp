<script setup lang="ts">
import { ArrowLeft, Play, RefreshCw, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState } from '@/shared/components'

import CountSettingsFields from '../components/CountSettingsFields.vue'
import SelectionScopeTabs from '../components/SelectionScopeTabs.vue'
import SelectionSummary from '../components/SelectionSummary.vue'
import { selectionOf, useAdHocForm } from '../composables/useAdHocForm'
import { useCategoryOptions } from '../composables/useCategoryOptions'
import { useCreateExecution } from '../composables/useCreateExecution'
import { useGroupOptions } from '../composables/useGroupOptions'
import { useResponsibles } from '../composables/useResponsibles'
import { useTablet } from '../composables/useScreen'
import { useSelectionPreview } from '../composables/useSelectionPreview'
import { OVERVIEW_ROUTE_NAME } from '../constants'
import type { AdHocFormValues } from '../types'

const router = useRouter()
const auth = useAuthStore()
const isAdmin = computed(() => auth.hasRole('admin'))
// Tablets read the summary before the selection (frame 20)
const tablet = useTablet()
const self = computed(() => (auth.user ? { id: auth.user.id, name: auth.user.name } : null))

const categories = useCategoryOptions()
const groups = useGroupOptions()
const responsibles = useResponsibles(isAdmin)
const creating = useCreateExecution()

// "Salvar rascunho" or "Iniciar contagem": the submit knows which one was pressed
const startNow = ref(false)
const form = useAdHocForm(isAdmin.value ? (self.value?.id ?? null) : null, async (values) => {
  await creating.create(values, startNow.value, isAdmin.value)
})
const values = form.useStore((state) => state.values)
const fieldMeta = form.useStore((state) => state.fieldMeta)
const submissionAttempts = form.useStore((state) => state.submissionAttempts)

function set<K extends keyof AdHocFormValues>(field: K, value: AdHocFormValues[K]): void {
  form.setFieldValue(field, value as never)
}

// The chosen items keep their names for the list; the form keeps the ids
const chosenItems = ref<{ id: string; name: string }[]>([])
watch(chosenItems, (items) => set('itemIds', items.map((item) => item.id)))

const selection = computed(() => selectionOf(values.value))
const preview = useSelectionPreview(selection)
// No item group counts in the CMV: the complete count is refused already in the preview (Stock-Count 37 §8.3)
const noCmvGroups = computed(
  () => values.value.scope === 'all' && preview.isError.value && toApiError(preview.error.value).code === 'COUNT_NO_CMV_GROUPS',
)
const previewData = computed(() => (selection.value && !noCmvGroups.value ? (preview.data.value ?? null) : null))

const SCOPE_FIELD = { all: null, categories: 'categoryIds', groups: 'groupIds', items: 'itemIds' } as const
/** The error of the selection: the server's first, then the schema's after a submit. */
const selectionError = computed(() => {
  if (creating.selectionError.value) return creating.selectionError.value
  const field = SCOPE_FIELD[values.value.scope]
  if (!field || submissionAttempts.value === 0) return undefined
  const first = fieldMeta.value[field]?.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
})
watch(selection, () => (creating.selectionError.value = null))

/** Nothing to count, or more than the limit (frame 19): "Iniciar contagem" is off. */
const blocked = computed(
  () => noCmvGroups.value || (previewData.value !== null && (previewData.value.item_count === 0 || previewData.value.too_large)),
)
const loading = computed(() => categories.isPending.value || groups.isPending.value)
const loadFailed = computed(() => categories.isError.value || groups.isError.value)
const busy = computed(() => creating.saving.value || loading.value)

async function submit(start: boolean): Promise<void> {
  startNow.value = start
  // The fields are not form.Field components: the errors of the last submit are only checked
  // again here, so a fixed field does not keep blocking the next one
  await form.validate('submit')
  await form.handleSubmit()
}

function retry(): void {
  if (categories.isError.value) void categories.refetch()
  if (groups.isError.value) void groups.refetch()
}

const countText = computed(() => {
  const count = previewData.value?.item_count ?? 0
  return `${count.toLocaleString('pt-BR')} ${count === 1 ? 'insumo' : 'insumos'}`
})
</script>

<template>
  <section aria-labelledby="ad-hoc-title" class="flex flex-col gap-6 pb-36 sm:pb-0">
    <RouterLink
      :to="{ name: OVERVIEW_ROUTE_NAME }"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Contagem
    </RouterLink>

    <header>
      <h1 id="ad-hoc-title" class="text-2xl font-bold tracking-tight text-text">Nova Contagem Avulsa</h1>
      <p class="mt-1 text-sm text-text-muted">Escolha o que contar. Uma contagem avulsa abre uma vez e não se repete.</p>
    </header>

    <div v-if="loadFailed" class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
      <BaseEmptyState
        title="Não foi possível carregar as opções"
        description="Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador."
        :icon="TriangleAlert"
      >
        <template #actions>
          <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="retry">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
    </div>

    <form v-else novalidate class="flex flex-col gap-6" @submit.prevent="submit(true)">
      <BaseAlert v-if="creating.alert.value" tone="danger" live>{{ creating.alert.value }}</BaseAlert>
      <BaseAlert v-if="creating.saveFailed.value" tone="danger" title="Erro ao salvar" live>
        Não foi possível salvar. Verifique sua conexão e tente novamente.
        <template #actions>
          <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="submit(startNow)">Tentar novamente</BaseButton>
        </template>
      </BaseAlert>

      <!-- On tablets the summary comes first, in full width (frame 20) -->
      <SelectionSummary v-if="tablet" :preview="previewData" :scope="values.scope" :loading="loading || preview.isFetching.value" />
      <div class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
        <SelectionScopeTabs
          :category-ids="values.categoryIds"
          :group-ids="values.groupIds"
          v-model:items="chosenItems"
          :scope="values.scope"
          :categories="categories.data.value ?? []"
          :groups="groups.data.value ?? []"
          :preview="previewData"
          :loading="loading"
          :preview-loading="preview.isFetching.value"
          :no-cmv-groups="noCmvGroups"
          :error="selectionError"
          @update:scope="set('scope', $event)"
          @update:category-ids="set('categoryIds', $event)"
          @update:group-ids="set('groupIds', $event)"
        />
      </div>

      <SelectionSummary v-if="!tablet" :preview="previewData" :scope="values.scope" :loading="loading || preview.isFetching.value" />

      <div class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
        <CountSettingsFields
          :responsible-id="values.responsibleId"
          :modality="values.modality"
          :instructions="values.instructions"
          :responsibles="responsibles.data.value ?? []"
          :locked="!isAdmin"
          :self="self"
          :responsible-error="creating.responsibleError.value ?? undefined"
          @update:responsible-id="set('responsibleId', $event)"
          @update:modality="set('modality', $event)"
          @update:instructions="set('instructions', $event)"
        />
      </div>

      <!-- At the end of the form; on phones fixed at the bottom with the count (§9.9) -->
      <div
        data-part="form-actions"
        class="fixed inset-x-0 bottom-0 z-10 flex flex-wrap items-center gap-3 border-t border-border bg-surface/95 px-4 py-3 backdrop-blur sm:static sm:flex-nowrap sm:border-0 sm:bg-transparent sm:p-0 sm:backdrop-blur-none"
      >
        <span data-part="mobile-count" class="w-full text-sm font-semibold text-text sm:hidden">{{ countText }}</span>
        <!-- Phones keep the two actions only: "Voltar para Contagem" is at the top -->
        <span class="hidden sm:inline-flex">
          <BaseButton variant="secondary" @click="router.push({ name: OVERVIEW_ROUTE_NAME })">Cancelar</BaseButton>
        </span>
        <span class="hidden flex-1 sm:block" />
        <BaseButton
          variant="secondary"
          class="flex-1 sm:flex-none"
          :disabled="busy || noCmvGroups"
          :loading="creating.saving.value && !startNow"
          @click="submit(false)"
        >
          Salvar rascunho
        </BaseButton>
        <BaseButton
          type="submit"
          :leading-icon="Play"
          class="flex-1 sm:flex-none"
          :disabled="busy || blocked"
          :loading="creating.saving.value && startNow"
        >
          Iniciar contagem
        </BaseButton>
      </div>
    </form>
  </section>
</template>
