<script setup lang="ts">
import { ArrowLeft, Play, RefreshCw, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseActionBar, BaseAlert, BaseButton, BaseConfirmDialog, BaseEmptyState } from '@/shared/components'
import { useLeaveGuard } from '@/shared/composables/useLeaveGuard'

import CardResponsiblesSection from '../components/CardResponsiblesSection.vue'
import CountNameField from '../components/CountNameField.vue'
import CountSettingsFields from '../components/CountSettingsFields.vue'
import SelectionScopeTabs from '../components/SelectionScopeTabs.vue'
import SelectionSummary from '../components/SelectionSummary.vue'
import { useCreateExecution } from '../composables/useCreateExecution'
import { useItemGroupOptions } from '../composables/useItemGroupOptions'
import { newCountChanged, newCountFormDefaults, selectionOf, useNewCountForm } from '../composables/useNewCountForm'
import { useResponsibles } from '../composables/useResponsibles'
import { usePhone, useTablet } from '../composables/useScreen'
import { useSelectionPreview } from '../composables/useSelectionPreview'
import { OVERVIEW_ROUTE_NAME } from '../constants'
import type { NewCountFormValues } from '../types'

const router = useRouter()
const auth = useAuthStore()
const isAdmin = computed(() => auth.hasRole('admin'))
// Tablets read the summary before the selection (frame 20)
const tablet = useTablet()
const phone = usePhone()
const self = computed(() => (auth.user ? { id: auth.user.id, name: auth.user.name } : null))

const itemGroups = useItemGroupOptions()
const responsibles = useResponsibles(isAdmin)
// The cards also take the cook; the same cache as the count's responsible (Stock-Count 55 §7)
const cardResponsibles = useResponsibles(isAdmin, { withCooks: true })
// Stock-Count 66: leaving with the form changed asks first; the redirect of a created count does not
const leaveGuard = useLeaveGuard(() => newCountChanged(values.value, defaults))
const creating = useCreateExecution(leaveGuard.allowNextLeave)

// "Salvar rascunho" or "Iniciar contagem": the submit knows which one was pressed
const startNow = ref(false)
const defaults = newCountFormDefaults(isAdmin.value ? (self.value?.id ?? null) : null)
const form = useNewCountForm(defaults.responsibleId, async (values) => {
  await creating.create(values, startNow.value, isAdmin.value, cardIds.value, self.value?.id ?? '')
})
const values = form.useStore((state) => state.values)
const fieldMeta = form.useStore((state) => state.fieldMeta)
const submissionAttempts = form.useStore((state) => state.submissionAttempts)

function set<K extends keyof NewCountFormValues>(field: K, value: NewCountFormValues[K]): void {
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

const SCOPE_FIELD = { all: null, item_groups: 'itemGroupIds', items: 'itemIds' } as const
/** The error of the selection: the server's first, then the schema's after a submit. */
const selectionError = computed(() => {
  if (creating.selectionError.value) return creating.selectionError.value
  const field = SCOPE_FIELD[values.value.scope]
  if (!field || submissionAttempts.value === 0) return undefined
  const first = fieldMeta.value[field]?.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
})
watch(selection, () => (creating.selectionError.value = null))

/** The cards of the preview: one per item group, the source of `cards` (§6.4). */
const cards = computed(() => (previewData.value?.groups ?? []).map((group) => ({ id: group.id, name: group.name, itemCount: group.item_count })))
const cardIds = computed(() => cards.value.map((card) => card.id))
// "Cards changed since the preview": ask for it again
watch(
  () => creating.previewStale.value,
  (stale) => {
    if (stale) void preview.refetch()
  },
)
// A chosen item group the preview left without a card is told in the summary
const chosenGroups = computed(() => (itemGroups.data.value ?? []).filter((group) => values.value.itemGroupIds.includes(group.id)))
const countResponsible = computed(() => {
  if (!isAdmin.value) return self.value
  const chosen = (responsibles.data.value ?? []).find((person) => person.id === values.value.responsibleId)
  return chosen ? { id: chosen.id, name: chosen.name } : self.value
})

const fieldError = (field: 'name') => {
  if (submissionAttempts.value === 0) return undefined
  const first = fieldMeta.value[field]?.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}
const nameError = computed(() => creating.nameError.value ?? fieldError('name'))

/** Nothing to count, or more than the limit (frame 19): "Iniciar contagem" is off. */
const blocked = computed(
  () => noCmvGroups.value || (previewData.value !== null && (previewData.value.item_count === 0 || previewData.value.too_large)),
)
const loading = computed(() => itemGroups.isPending.value)
const loadFailed = computed(() => itemGroups.isError.value)
const busy = computed(() => creating.saving.value || loading.value)

async function submit(start: boolean): Promise<void> {
  startNow.value = start
  // The fields are not form.Field components: the errors of the last submit are only checked
  // again here, so a fixed field does not keep blocking the next one
  await form.validate('submit')
  await form.handleSubmit()
}

function retry(): void {
  void itemGroups.refetch()
}

const countText = computed(() => {
  const count = previewData.value?.item_count ?? 0
  const cardCount = cards.value.length
  return `${count.toLocaleString('pt-BR')} ${count === 1 ? 'insumo' : 'insumos'} · ${cardCount.toLocaleString('pt-BR')} ${cardCount === 1 ? 'cartão' : 'cartões'}`
})
</script>

<template>
  <section aria-labelledby="new-count-title" class="flex flex-col gap-6 pb-36 sm:pb-0">
    <RouterLink
      :to="{ name: OVERVIEW_ROUTE_NAME }"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Contagem
    </RouterLink>

    <header>
      <h1 id="new-count-title" class="text-2xl font-bold tracking-tight text-text">Nova Contagem</h1>
      <p class="mt-1 text-sm text-text-muted">Dê um nome, escolha o que contar e quem conta cada cartão.</p>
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

      <div class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
        <CountNameField :model-value="values.name" :error="nameError" @update:model-value="set('name', $event)" />
      </div>

      <!-- On tablets the summary comes first, in full width (frame 20) -->
      <SelectionSummary v-if="tablet" :preview="previewData" :scope="values.scope" :chosen-groups="chosenGroups" :loading="loading || preview.isFetching.value" />
      <div class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
        <SelectionScopeTabs
          :item-group-ids="values.itemGroupIds"
          v-model:items="chosenItems"
          :scope="values.scope"
          :item-groups="itemGroups.data.value ?? []"
          :preview="previewData"
          :loading="loading"
          :preview-loading="preview.isFetching.value"
          :no-cmv-groups="noCmvGroups"
          :error="selectionError"
          @update:scope="set('scope', $event)"
          @update:item-group-ids="set('itemGroupIds', $event)"
        />
      </div>

      <SelectionSummary v-if="!tablet" :preview="previewData" :scope="values.scope" :chosen-groups="chosenGroups" :loading="loading || preview.isFetching.value" />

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

      <div class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
        <CardResponsiblesSection
          :chosen="values.cardResponsibles"
          :cards="cards"
          :count-responsible="countResponsible"
          :responsibles="isAdmin ? (cardResponsibles.data.value ?? []) : null"
          :loading="preview.isFetching.value && cards.length === 0"
          :error="creating.cardsError.value ?? undefined"
          @update:chosen="set('cardResponsibles', $event)"
        />
      </div>

      <!-- At the end of the form; the bar sticks to the window with the count (§9.9, UI 18) -->
      <BaseActionBar data-part="form-actions" label="Ações da contagem">
        <!-- Phones keep the two actions only: "Voltar para Contagem" is at the top -->
        <template v-if="!phone" #start>
          <BaseButton variant="secondary" size="sm" @click="router.push({ name: OVERVIEW_ROUTE_NAME })">Cancelar</BaseButton>
        </template>
        <template #status><span data-part="mobile-count" class="font-semibold text-text">{{ countText }}</span></template>
        <template #end>
          <BaseButton variant="secondary" size="sm" :disabled="busy || noCmvGroups" :loading="creating.saving.value && !startNow" @click="submit(false)">
            Salvar rascunho
          </BaseButton>
          <BaseButton type="submit" size="sm" :leading-icon="Play" :disabled="busy || blocked" :loading="creating.saving.value && startNow">
            Iniciar contagem
          </BaseButton>
        </template>
      </BaseActionBar>
    </form>

    <BaseConfirmDialog v-model:open="leaveGuard.confirmOpen.value" title="Sair sem salvar a contagem?" confirm-label="Sair" cancel-label="Continuar editando" @confirm="leaveGuard.leave">
      O que você preencheu se perde.
    </BaseConfirmDialog>
  </section>
</template>
