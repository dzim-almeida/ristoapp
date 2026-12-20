<script setup lang="ts">
import { ArrowLeft, Plus } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseButton, BaseTableFooter } from '@/shared/components'

import GroupsFilters from '../components/GroupsFilters.vue'
import GroupsTable from '../components/GroupsTable.vue'
import { useCategoryOptions } from '../composables/useCategoryOptions'
import { useGroups } from '../composables/useGroups'
import { useGroupsFilters } from '../composables/useGroupsFilters'
import { useSetGroupStatus } from '../composables/useSetGroupStatus'
import { GROUP_NEW_ROUTE_NAME, OVERVIEW_ROUTE_NAME, PAGE_SIZE } from '../constants'
import type { GroupListEntry } from '../types'

const router = useRouter()
const auth = useAuthStore()
// Only the admin creates and edits groups; the stockist reads (decision 13)
const canCreate = computed(() => auth.hasRole('admin') && router.hasRoute(GROUP_NEW_ROUTE_NAME))

const { filters, searchText, hasActiveFilters, applySearch, setFilter, setPage, clear } = useGroupsFilters()
const groups = useGroups(filters)
const categories = useCategoryOptions()
const status = useSetGroupStatus()

const page = computed(() => groups.data.value)
const loadError = computed(() => groups.isError.value)

// The page asked is past the end (an old link): the last one
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// The notice of the form that saved, carried in the navigation state (Stock-Count 08 §10)
const initialNotice = router.options.history.state?.notice
const notice = ref<string | null>(typeof initialNotice === 'string' ? initialNotice : null)
// Read once: the history state survives a reload, and the notice must not come back with it
if (notice.value) router.options.history.replace(router.currentRoute.value.fullPath, { ...router.options.history.state, notice: null })

async function changeStatus(group: GroupListEntry, isActive: boolean): Promise<void> {
  notice.value = await status.setStatus(group, isActive)
}
</script>

<template>
  <section aria-labelledby="groups-title" class="flex flex-col gap-6">
    <RouterLink
      :to="{ name: OVERVIEW_ROUTE_NAME }"
      class="inline-flex w-fit items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium text-text-body hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <ArrowLeft class="size-4" aria-hidden="true" />
      Voltar para Contagem
    </RouterLink>

    <header class="flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 id="groups-title" class="text-2xl font-bold tracking-tight text-text">Grupos de Insumos</h1>
        <p class="mt-1 text-sm text-text-muted">Agrupe insumos por local ou tipo e defina a ordem em que serão contados.</p>
      </div>
      <BaseButton v-if="canCreate" :leading-icon="Plus" class="w-full sm:w-auto" @click="router.push({ name: GROUP_NEW_ROUTE_NAME })">
        Novo grupo
      </BaseButton>
    </header>

    <BaseAlert v-if="notice" floating tone="success" live>{{ notice }}</BaseAlert>
    <BaseAlert v-if="status.error.value" tone="danger" live>{{ status.error.value }}</BaseAlert>

    <!-- On phones the search stays under the top bar while the cards scroll (frame 13): no overflow clip there -->
    <div class="rounded-2xl border border-border/90 bg-surface shadow-field sm:overflow-hidden">
      <h2 class="sr-only">Grupos</h2>
      <GroupsFilters
        v-model:search-text="searchText"
        :filters="filters"
        :categories="categories.data.value ?? []"
        :disabled="groups.isPending.value"
        data-part="groups-filters"
        class="border-b border-divider bg-surface-muted/40 p-5 max-sm:sticky max-sm:top-16 max-sm:z-10 max-sm:rounded-t-2xl max-sm:bg-surface max-sm:p-4"
        @apply-search="applySearch"
        @change="setFilter"
        @clear="clear"
      />
      <GroupsTable
        :groups="loadError ? [] : (page?.data ?? [])"
        :loading="groups.isPending.value"
        :busy="groups.isPlaceholderData.value"
        :error="loadError"
        :has-filters="hasActiveFilters"
        @retry="groups.refetch()"
        @clear-filters="clear"
        @set-status="changeStatus"
      />
      <BaseTableFooter
        v-if="page && !loadError && page.data.length > 0"
        :page="filters.page"
        :page-size="PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="(n: number) => (n === 1 ? 'grupo' : 'grupos')"
        @update:page="setPage"
      />
    </div>
  </section>
</template>
