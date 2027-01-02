<script setup lang="ts">
import { UserPlus } from '@lucide/vue'
import { computed, nextTick, watch } from 'vue'
import { onBeforeRouteLeave, RouterLink } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseConfirmDialog, BaseTableFooter } from '@/shared/components'

import EditMemberDialog from '../components/EditMemberDialog.vue'
import TeamFilters from '../components/TeamFilters.vue'
import TeamMembersTable from '../components/TeamMembersTable.vue'
import TeamSummaryCards from '../components/TeamSummaryCards.vue'
import TemporaryPasswordDialog from '../components/TemporaryPasswordDialog.vue'
import { useMemberActions } from '../composables/useMemberActions'
import { useTeamFilters } from '../composables/useTeamFilters'
import { useTeamMembers } from '../composables/useTeamMembers'
import { useTeamSummary } from '../composables/useTeamSummary'
import { PASSWORD_SAFE_EXITS, TEAM_PAGE_SIZE } from '../constants'
import { readTeamNotice } from '../schemas/add-member.schema'
import { membersNoun } from '../utils'

const auth = useAuthStore()
const { filters, searchText, hasActiveFilters, applySearch, setRole, setStatus, setPage, clear } = useTeamFilters()
const members = useTeamMembers(filters)
const summary = useTeamSummary()
const actions = useMemberActions()

// Notice of the registration, brought by history.state: read once and removed, so an
// F5 or a "Back" does not show it again (Team 05 §9.1, as the login in Auth 15 §7.3)
const teamNotice = readTeamNotice(history.state)
if (teamNotice) {
  actions.announce(teamNotice)
  history.replaceState({ ...history.state, teamNotice: undefined }, '')
}

// A new temporary password on screen holds the page, as in the registration (Team 05 D6)
onBeforeRouteLeave((to) => {
  if (!actions.issued.value) return true
  if (PASSWORD_SAFE_EXITS.includes(String(to.name))) {
    actions.discardPassword()
    return true
  }
  return false
})

const page = computed(() => members.data.value)
const loadError = computed(() => (members.error.value ? toApiError(members.error.value).message : null))

function retry(): void {
  void members.refetch()
  void summary.refetch()
}

// The page asked is past the end (e.g. the last member of the last page was deleted)
watch(page, (current) => {
  const totalPages = current?.meta.total_pages ?? 0
  if (totalPages > 0 && filters.value.page > totalPages) void setPage(totalPages)
})

// After a deletion the row is gone: the focus goes to the table title, not to the body
watch(actions.removals, async () => {
  await nextTick()
  document.getElementById('team-members-title')?.focus()
})

const confirmOpen = computed({
  get: () => actions.confirmOpen.value,
  set: (value) => {
    if (!value) actions.cancel()
  },
})

const editOpen = computed({
  get: () => actions.editing.value !== null,
  set: (value) => {
    if (!value) actions.closeEdit()
  },
})
</script>

<template>
  <section aria-labelledby="team-title" class="flex flex-col gap-6">
    <!-- Measures of the Figma header (225:83) -->
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 id="team-title" class="text-2xl font-bold tracking-tight text-text">Gestão de Equipe</h1>
        <p class="mt-1 text-sm text-text-muted">Gerenciamento de membros, acessos e cargos da unidade atual.</p>
      </div>
      <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
      <RouterLink v-slot="{ navigate }" :to="{ name: 'equipe-novo' }" custom>
        <BaseButton :leading-icon="UserPlus" class="w-full sm:w-auto" @click="navigate">Adicionar Membro</BaseButton>
      </RouterLink>
    </header>

    <BaseAlert v-if="actions.notice.value" floating tone="success" live>{{ actions.notice.value }}</BaseAlert>
    <BaseAlert v-if="actions.errorNotice.value" floating tone="danger" live>{{ actions.errorNotice.value }}</BaseAlert>

    <TeamSummaryCards
      :summary="summary.data.value ?? null"
      :loading="summary.isPending.value"
      :error="summary.isError.value"
    />

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <h2 id="team-members-title" tabindex="-1" class="sr-only">Membros da equipe</h2>
      <TeamFilters
        v-model:search-text="searchText"
        :role="filters.role"
        :status="filters.status"
        class="border-b border-divider bg-surface-muted/40 p-5"
        @apply-search="applySearch"
        @update:role="setRole"
        @update:status="setStatus"
      />
      <TeamMembersTable
        :members="loadError ? [] : (page?.data ?? [])"
        :current-user-id="auth.user?.id ?? null"
        :current-user-is-owner="auth.company?.is_owner ?? false"
        :loading="members.isPending.value"
        :busy="members.isPlaceholderData.value"
        :actions-disabled="actions.busy.value"
        :error="loadError"
        :has-filters="hasActiveFilters"
        @request="actions.request"
        @clear-filters="clear"
        @retry="retry"
      />
      <BaseTableFooter
        v-if="page && !loadError"
        :page="filters.page"
        :page-size="TEAM_PAGE_SIZE"
        :count="page.data.length"
        :total="page.meta.total_items"
        :noun="membersNoun"
        @update:page="setPage"
      />
    </div>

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

    <EditMemberDialog
      v-model:open="editOpen"
      :member="actions.editing.value"
      :errors="actions.profileErrors.value"
      :error="actions.dialogError.value"
      :pending="actions.busy.value"
      @save="actions.saveProfile"
    />

    <TemporaryPasswordDialog
      :open="actions.issued.value !== null"
      variant="reset"
      :name="actions.issued.value?.member.name ?? ''"
      :email="actions.issued.value?.member.email ?? ''"
      :password="actions.issued.value?.temporary_password ?? ''"
      @finish="actions.finishPassword"
    />
  </section>
</template>
