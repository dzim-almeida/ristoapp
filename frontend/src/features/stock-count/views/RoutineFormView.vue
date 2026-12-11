<script setup lang="ts">
import { ArrowLeft, Info, RefreshCw, SearchX } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { onBeforeRouteLeave, RouterLink, useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseConfirmDialog, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import AddGroupsDialog from '../components/AddGroupsDialog.vue'
import RoutineFormFields from '../components/RoutineFormFields.vue'
import RoutineScopeSection from '../components/RoutineScopeSection.vue'
import ScheduleFields from '../components/ScheduleFields.vue'
import { useGroupOptions } from '../composables/useGroupOptions'
import { useResponsibles } from '../composables/useResponsibles'
import { useRoutine } from '../composables/useRoutine'
import { fromGroupOption, fromRoutine, routineFormDefaults, toPreviewBody, useRoutineForm } from '../composables/useRoutineForm'
import { useRoutinePreview } from '../composables/useRoutinePreview'
import { useSaveRoutine } from '../composables/useSaveRoutine'
import { GROUP_NEW_ROUTE_NAME, OVERVIEW_ROUTE_NAME, ROUTINE_EDIT_ROUTE_NAME, ROUTINE_NEW_ROUTE_NAME, ROUTINE_ROUTE_NAME } from '../constants'
import { useRoutineDraftStore } from '../store'
import type { Frequency, GroupOption, RoutineFormGroup, RoutineFormValues } from '../types'
import { formatDate, localToday } from '../utils'

const route = useRoute()
const router = useRouter()

const routineId = computed(() => (typeof route.params.routineId === 'string' ? route.params.routineId : null))
const editing = computed(() => routineId.value !== null)
const detail = useRoutine(routineId)
const original = computed(() => detail.data.value ?? null)
const options = useGroupOptions()
const responsibles = useResponsibles(ref(true))
const saving = useSaveRoutine()
const drafts = useRoutineDraftStore()

// Leaving after a save, after "Descartar" or to create a group goes without the question
const leaving = ref(false)

const form = useRoutineForm(async (values) => {
  leaving.value = true
  if (!(await saving.save(values, original.value))) leaving.value = false
})
const values = form.useStore((state) => state.values)
const fieldMeta = form.useStore((state) => state.fieldMeta)
const submissionAttempts = form.useStore((state) => state.submissionAttempts)
const submitted = computed(() => submissionAttempts.value > 0)

function set<K extends keyof RoutineFormValues>(field: K, value: RoutineFormValues[K]): void {
  form.setFieldValue(field, value as never)
}

// --- the values: the draft kept by "Criar novo grupo" (§9.5), the saved routine, or empty ----------
const draft = drafts.take(editing.value ? 'edit' : 'new', routineId.value)
if (draft) form.reset(draft.values)

// The group created on the way (Stock-Count 08 hands its id back in the navigation state)
const initialCreated = router.options.history.state?.createdGroupId
const createdGroupId = ref(typeof initialCreated === 'string' ? initialCreated : null)
// Read once: the history state survives a reload
if (createdGroupId.value) router.options.history.replace(route.fullPath, { ...router.options.history.state, createdGroupId: null })

const baseline = ref(JSON.stringify(routineFormDefaults()))
watch(
  [() => detail.data.value, () => options.data.value, () => options.isError.value],
  ([routine, groupOptions, optionsFailed]) => {
    if (!routine || (!groupOptions && !optionsFailed)) return
    const loaded = fromRoutine(routine, groupOptions ?? [])
    baseline.value = JSON.stringify(loaded)
    if (!draft) form.reset(loaded)
  },
  { immediate: true },
)
const dirty = computed(() => JSON.stringify(values.value) !== baseline.value)

// --- messages ------------------------------------------------------------------------------------
type Field = 'name' | 'instructions' | 'defaultResponsibleId' | 'weekdays' | 'monthDay' | 'startsOn' | 'scheduledTime' | 'groups'

/** The message of a field: the server's first, then the schema's once blurred or after a submit. */
function message(field: Field): string | undefined {
  const server = saving.errors.value[field as keyof typeof saving.errors.value]
  if (server) return server
  const meta = fieldMeta.value[field]
  if (!meta || (!meta.isBlurred && !submitted.value)) return undefined
  const first = meta.errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

/** The fields are not form.Field components: the blur is marked by hand (frontend rules §4). */
function blur(field: Field): void {
  form.setFieldMeta(field, (meta) => ({ ...meta, isBlurred: true, isTouched: true }))
}

// A new name drops the "name taken" error of the server; the same for the others
watch(
  () => values.value.name,
  () => (saving.errors.value = { ...saving.errors.value, name: undefined }),
)
watch(
  () => values.value.defaultResponsibleId,
  () => (saving.errors.value = { ...saving.errors.value, defaultResponsibleId: undefined }),
)
watch(
  () => [values.value.groups, values.value.allItems],
  () => (saving.errors.value = { ...saving.errors.value, groups: undefined }),
)

const modalityLocked = computed(() => Boolean(original.value?.modality_locked) || saving.modalityLocked.value)
// ROUTINE_MODALITY_LOCKED: the field goes back to the saved value (§6)
watch(saving.modalityLocked, (locked) => {
  if (locked && original.value) set('modality', original.value.modality)
})

// --- schedule --------------------------------------------------------------------------------------
/** Each frequency keeps only its own field (the backend refuses the others). */
function setFrequency(frequency: Frequency): void {
  set('frequency', frequency)
  if (frequency !== 'weekly') set('weekdays', [])
  if (frequency !== 'monthly') set('monthDay', null)
  if (frequency !== 'biweekly') set('startsOn', null)
  else if (values.value.startsOn === null) set('startsOn', original.value?.starts_on ?? localToday(new Date()))
}

const preview = useRoutinePreview(computed(() => toPreviewBody(values.value)))
const previewData = computed(() => (toPreviewBody(values.value) ? (preview.data.value ?? null) : null))
// The total of all items never shows the previous answer of the groups (keepPreviousData)
const scopePreview = computed(() => (values.value.allItems && preview.isPlaceholderData.value ? null : previewData.value))

// --- groups ------------------------------------------------------------------------------------------
const groups = computed<RoutineFormGroup[]>({
  get: () => values.value.groups,
  set: (next) => set('groups', next),
})
// The group created on the way joins the routine once the active options bring it
watch(
  () => options.data.value,
  (groupOptions) => {
    const created = groupOptions?.find((option) => option.id === createdGroupId.value)
    if (!created) return
    createdGroupId.value = null
    if (!groups.value.some((group) => group.id === created.id)) groups.value = [...groups.value, fromGroupOption(created)]
  },
  { immediate: true },
)

// Editing a routine of groups: "Todos os insumos" drops its groups on save (Stock-Count 26 §6.2)
const savedGroupCount = computed(() => (original.value && !original.value.all_items ? original.value.groups.length : 0))

const addOpen = ref(false)
function addGroups(chosen: GroupOption[]): void {
  groups.value = [...groups.value, ...chosen.map(fromGroupOption)]
  blur('groups')
}
function removeGroup(id: string): void {
  groups.value = groups.value.filter((group) => group.id !== id)
  blur('groups')
}

/** "Criar novo grupo": the form is kept in memory and comes back filled (§9.5). */
function createGroup(): void {
  drafts.keep({ mode: editing.value ? 'edit' : 'new', routineId: routineId.value, values: JSON.parse(JSON.stringify(values.value)) })
  leaving.value = true
  addOpen.value = false
  const query = editing.value ? { retorno: ROUTINE_EDIT_ROUTE_NAME, rotina: routineId.value! } : { retorno: ROUTINE_NEW_ROUTE_NAME }
  void router.push({ name: GROUP_NEW_ROUTE_NAME, query })
}

async function submit(): Promise<void> {
  // The fields are not form.Field components: the errors of the last submit are only checked
  // again here, so a fixed field does not keep blocking the next one
  await form.validate('submit')
  await form.handleSubmit()
}

// --- leaving with changes ------------------------------------------------------------------------------
const backRoute = computed<RouteLocationRaw>(() =>
  editing.value ? { name: ROUTINE_ROUTE_NAME, params: { routineId: routineId.value! } } : { name: OVERVIEW_ROUTE_NAME },
)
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
  () => saving.notFound.value || (detail.isError.value && toApiError(detail.error.value).code === 'ROUTINE_NOT_FOUND'),
)
const loadFailed = computed(() => detail.isError.value && !notFound.value)
const loading = computed(() => editing.value && (detail.isPending.value || (options.isPending.value && !draft)))
</script>

<template>
  <section aria-labelledby="routine-form-title" class="flex flex-col gap-6 pb-28 sm:pb-0">
    <RouterLink
      :to="{ name: OVERVIEW_ROUTE_NAME }"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Contagem
    </RouterLink>

    <BaseEmptyState
      v-if="notFound"
      title="Rotina não encontrada"
      description="A rotina pode ter sido removida do endereço ou não pertence a este restaurante."
      :icon="SearchX"
    >
      <template #actions>
        <BaseButton variant="secondary" @click="router.push({ name: OVERVIEW_ROUTE_NAME })">Voltar para Contagem</BaseButton>
      </template>
    </BaseEmptyState>

    <template v-else>
      <header>
        <h1 id="routine-form-title" class="text-2xl font-bold tracking-tight text-text">
          {{ editing ? 'Editar Rotina de Contagem' : 'Criar Rotina de Contagem' }}
        </h1>
        <p class="mt-1 text-sm text-text-muted">Defina o que contar, quem conta e com que frequência.</p>
        <p v-if="original" data-part="last-change" class="mt-1 text-xs text-text-muted">
          Última alteração por {{ original.last_changed_by_name }} em {{ formatDate(original.updated_at) }}.
        </p>
      </header>

      <BaseAlert v-if="editing && !loadFailed" data-part="edit-notice" tone="neutral" :icon="Info">
        As alterações valem a partir da próxima ocorrência. Contagens já abertas mantêm a configuração com que foram iniciadas.
      </BaseAlert>
      <BaseAlert v-if="loadFailed" tone="danger" title="Não foi possível carregar a rotina" live>
        Verifique sua conexão e tente novamente. Se o problema continuar, avise o administrador.
        <template #actions>
          <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="detail.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseAlert>
      <!-- The network block of frame 11: the form stays filled -->
      <BaseAlert v-if="saving.saveFailed.value" tone="danger" title="Erro ao salvar" live>
        Não foi possível salvar. Verifique sua conexão e tente novamente.
        <template #actions>
          <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="submit">Tentar novamente</BaseButton>
        </template>
      </BaseAlert>

      <div v-if="loading" class="flex flex-col gap-4" aria-busy="true">
        <BaseSkeleton width="w-full" height="h-72" />
        <BaseSkeleton width="w-full" height="h-48" />
        <BaseSkeleton width="w-full" height="h-48" />
      </div>
      <form v-else-if="!loadFailed" novalidate class="flex flex-col gap-6" @submit.prevent="submit">
        <div class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
          <RoutineFormFields
            :name="values.name"
            :instructions="values.instructions"
            :responsible-id="values.defaultResponsibleId"
            :modality="values.modality"
            :responsibles="responsibles.data.value ?? []"
            :modality-locked="modalityLocked"
            :name-error="message('name')"
            :instructions-error="message('instructions')"
            :responsible-error="message('defaultResponsibleId')"
            :modality-error="saving.errors.value.modality"
            @update:name="set('name', $event)"
            @update:instructions="set('instructions', $event)"
            @update:responsible-id="set('defaultResponsibleId', $event)"
            @update:modality="set('modality', $event)"
            @blur="blur"
          />
        </div>
        <div class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
          <ScheduleFields
            :frequency="values.frequency"
            :weekdays="values.weekdays"
            :month-day="values.monthDay"
            :starts-on="values.startsOn"
            :scheduled-time="values.scheduledTime"
            :preview="previewData"
            :weekdays-error="message('weekdays')"
            :month-day-error="message('monthDay')"
            :starts-on-error="message('startsOn')"
            :scheduled-time-error="message('scheduledTime')"
            @update:frequency="setFrequency"
            @update:weekdays="set('weekdays', $event)"
            @update:month-day="set('monthDay', $event)"
            @update:starts-on="set('startsOn', $event)"
            @update:scheduled-time="set('scheduledTime', $event)"
            @blur="blur"
          />
        </div>
        <div class="rounded-2xl border border-border/90 bg-surface p-5 shadow-field sm:p-6">
          <RoutineScopeSection
            :all-items="values.allItems"
            :groups="groups"
            :preview="scopePreview"
            :schedule-incomplete="toPreviewBody(values) === null"
            :error="message('groups')"
            :saved-group-count="savedGroupCount"
            @update:all-items="set('allItems', $event)"
            @remove="removeGroup"
            @add="addOpen = true"
          />
        </div>

        <!-- At the end of the form; fixed at the bottom with full-width buttons on phones -->
        <div
          data-part="form-actions"
          class="fixed inset-x-0 bottom-0 z-10 flex items-center justify-between gap-3 border-t border-border bg-surface/95 px-4 py-3 backdrop-blur sm:static sm:border-0 sm:bg-transparent sm:p-0 sm:backdrop-blur-none"
        >
          <BaseButton variant="secondary" class="flex-1 sm:flex-none" @click="router.push(backRoute)">Cancelar</BaseButton>
          <BaseButton type="submit" class="flex-1 sm:flex-none" :loading="saving.saving.value">
            {{ editing ? 'Salvar alterações' : 'Salvar rotina' }}
          </BaseButton>
        </div>
      </form>
    </template>

    <AddGroupsDialog v-model:open="addOpen" :existing-ids="groups.map((group) => group.id)" @add="addGroups" @create-group="createGroup" />
    <BaseConfirmDialog
      v-model:open="confirmLeave"
      title="Descartar as alterações?"
      confirm-label="Descartar"
      cancel-label="Continuar editando"
      tone="danger"
      @confirm="discard"
    >
      O que você mudou nesta rotina ainda não foi salvo.
    </BaseConfirmDialog>
  </section>
</template>
