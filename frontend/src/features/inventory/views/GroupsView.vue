<script setup lang="ts">
import { ArrowLeft, Plus } from '@lucide/vue'
import { computed, nextTick, ref, shallowRef, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseBadge, BaseButton, BaseConfirmDialog, BaseDialog, BaseTableFooter } from '@/shared/components'

import GroupFilters from '../components/GroupFilters.vue'
import GroupFormDialog from '../components/GroupFormDialog.vue'
import GroupsTable from '../components/GroupsTable.vue'
import { useGroupActions } from '../composables/useGroupActions'
import { useGroupFilters } from '../composables/useGroupFilters'
import { useGroupOptions } from '../composables/useGroupOptions'
import { useGroups } from '../composables/useGroups'
import { GROUP_GONE_NOTICE, GROUPS_PAGE_SIZE } from '../constants'
import { GROUP_DETAIL_ROUTE_NAME, GROUPS_ROUTE_NAME, INVENTORY_OVERVIEW_ROUTE_NAME } from '../route'
import { GROUP_LIMIT } from '../schemas/group.schema'
import type { Group, GroupAction } from '../types'
import { groupNotice, groupsNoun } from '../utils'

// "Voltar para Estoque" only when the user came from the inventory module: vue-router keeps
// the page left behind in history.state.back (an F5 keeps it too). It always goes to the
// overview, even when the user came from a group's detail; opened by its address, no button
const router = useRouter()
const inventoryPath = router.resolve({ name: INVENTORY_OVERVIEW_ROUTE_NAME }).path
const cameFromInventory = ((): boolean => {
  const back: unknown = history.state?.back
  if (typeof back !== 'string') return false
  const left = router.resolve(back)
  const inInventory = left.path === inventoryPath || left.path.startsWith(`${inventoryPath}/`)
  return inInventory && left.name !== GROUPS_ROUTE_NAME
})()

const auth = useAuthStore()
// Everyone who sees Estoque reads the groups; only the admin writes (decision 15). The API
// answers 403 to the others: the role here only hides the controls
const isAdmin = computed(() => auth.hasRole('admin'))

const { filters, searchText, hasActiveFilters, applySearch, setPage, setCmv, clear } = useGroupFilters()
const groups = useGroups(filters)
const options = useGroupOptions()
const actions = useGroupActions()

const page = computed(() => groups.data.value)
const loadError = computed(() => (groups.error.value ? toApiError(groups.error.value).message : null))

// The counter is the company's, not the search's (D3): it comes from the options
const groupCount = computed(() => options.data.value?.length ?? null)
const atLimit = computed(() => (groupCount.value ?? 0) >= GROUP_LIMIT)

// The page asked is past the end (e.g. the last group of the last page was deleted)
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// After a deletion the row is gone: the focus goes to the table title
watch(actions.removals, async () => {
  await nextTick()
  document.getElementById('groups-title')?.focus()
})

// --- form dialog (new and rename) ----------------------------------------------------------
const formOpen = ref(false)
const editing = shallowRef<Group | null>(null)

function openCreate(): void {
  editing.value = null
  formOpen.value = true
}

function onRequest(action: GroupAction, group: Group): void {
  if (action.kind === 'view') {
    void router.push({ name: GROUP_DETAIL_ROUTE_NAME, params: { groupId: group.id } })
    return
  }
  if (action.kind === 'rename') {
    editing.value = group
    formOpen.value = true
    return
  }
  actions.request(action, group)
}

function onSaved(group: Group, created: boolean): void {
  actions.announce(groupNotice(created ? 'created' : 'renamed', group.name))
}

function onGone(): void {
  actions.announce(GROUP_GONE_NOTICE)
}

const confirmOpen = computed({
  get: () => actions.confirmOpen.value,
  set: (value) => {
    if (!value) actions.cancel()
  },
})

const explanationOpen = computed({
  get: () => actions.explanation.value !== null,
  set: (value) => {
    if (!value) actions.closeExplanation()
  },
})

function viewItems(): void {
  const target = actions.explanation.value?.action.to
  actions.closeExplanation()
  if (target) void router.push(target)
}
</script>

<template>
  <section aria-labelledby="groups-page-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div class="min-w-0 flex-1 basis-80">
        <div v-if="cameFromInventory" class="pb-3">
          <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
          <RouterLink v-slot="{ navigate }" :to="{ name: INVENTORY_OVERVIEW_ROUTE_NAME }" custom>
            <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Estoque</BaseButton>
          </RouterLink>
        </div>
        <h1 id="groups-page-title" class="mt-1 text-2xl font-bold tracking-tight text-text">Grupos de Insumo</h1>
        <p class="mt-1 max-w-[560px] text-sm text-text-muted">
          Organize os insumos do restaurante em até {{ GROUP_LIMIT }} grupos. Cada grupo tem as suas categorias.
        </p>
      </div>
      <div v-if="isAdmin" data-part="header-actions" class="flex flex-wrap items-center gap-3">
        <BaseBadge v-if="groupCount !== null" size="md" :tone="atLimit ? 'amber' : 'neutral'">
          {{ groupCount }} de {{ GROUP_LIMIT }} grupos
        </BaseBadge>
        <BaseButton :leading-icon="Plus" :disabled="atLimit" class="w-full sm:w-auto" @click="openCreate">Novo Grupo</BaseButton>
      </div>
    </header>

    <BaseAlert v-if="isAdmin && atLimit" tone="warning" title="Limite de grupos atingido">
      Exclua um grupo sem insumos para poder criar outro.
    </BaseAlert>

    <!-- Floats over the bottom of the screen: the message does not push the filters and the table (audit ENH-003).
         It clears itself after a few seconds (useNotice) -->
    <div v-if="actions.notice.value" class="pointer-events-none fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md">
      <BaseAlert class="pointer-events-auto shadow-popover" :tone="actions.noticeTone.value" live>{{ actions.notice.value }}</BaseAlert>
    </div>

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 id="groups-title" tabindex="-1" class="sr-only">Grupos</h2>
      <GroupFilters
        v-model:search-text="searchText"
        :cmv="filters.cmv"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:cmv="setCmv"
      />
      <GroupsTable
        :groups="loadError ? [] : (page?.data ?? [])"
        :can-write="isAdmin"
        :loading="groups.isPending.value"
        :busy="groups.isPlaceholderData.value"
        :actions-disabled="actions.busy.value"
        :error="loadError"
        :has-filters="hasActiveFilters || filters.page > 1"
        @request="onRequest"
        @clear-filters="clear"
        @retry="groups.refetch()"
        @create="openCreate"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="GROUPS_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="groupsNoun"
        @update:page="setPage"
      />
    </div>

    <GroupFormDialog v-model:open="formOpen" :group="editing" @saved="onSaved" @gone="onGone" />

    <BaseConfirmDialog
      v-model:open="confirmOpen"
      :title="actions.confirmation.value?.title ?? ''"
      :confirm-label="actions.confirmation.value?.confirmLabel ?? ''"
      :tone="actions.confirmation.value?.tone"
      :loading="actions.busy.value"
      @confirm="actions.confirm"
    >
      <p>{{ actions.confirmation.value?.body }}</p>
      <BaseAlert v-if="actions.dialogError.value" tone="danger" live class="mt-4">{{ actions.dialogError.value }}</BaseAlert>
    </BaseConfirmDialog>

    <BaseDialog v-model:open="explanationOpen" :title="actions.explanation.value?.title ?? ''" size="sm">
      <p class="text-sm text-text-body">{{ actions.explanation.value?.body }}</p>
      <template #footer>
        <BaseButton variant="secondary" size="sm" @click="viewItems">{{ actions.explanation.value?.action.label }}</BaseButton>
        <BaseButton size="sm" @click="explanationOpen = false">Entendi</BaseButton>
      </template>
    </BaseDialog>
  </section>
</template>
