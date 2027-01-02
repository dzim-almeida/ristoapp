<script setup lang="ts">
import { Lock } from '@lucide/vue'

import { BaseAvatar, BaseBadge, BaseButton, BaseEmptyState, BaseIconButton, BaseTable, type TableColumn } from '@/shared/components'

import type { MemberAction, TeamMember } from '../types'
import { formatJoinedAt, memberLockReason } from '../utils'
import MemberActionsMenu from './MemberActionsMenu.vue'
import MemberRoleBadge from './MemberRoleBadge.vue'
import MemberStatusBadge from './MemberStatusBadge.vue'

const {
  members,
  currentUserId,
  currentUserIsOwner = false,
  loading = false,
  busy = false,
  actionsDisabled = false,
  error = null,
  hasFilters = false,
} = defineProps<{
  members: TeamMember[]
  /** user_id of the session: the "Você" row has no menu (team agreement, decision 11). */
  currentUserId: string | null
  /** company.is_owner of the session: only the owner acts on another admin (Team 07 §4). */
  currentUserIsOwner?: boolean
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Another action is running. */
  actionsDisabled?: boolean
  /** Message of the failed load. */
  error?: string | null
  hasFilters?: boolean
}>()

const emit = defineEmits<{
  request: [action: MemberAction, member: TeamMember]
  clearFilters: []
  retry: []
}>()

const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Colaborador' },
  { key: 'role', label: 'Cargo' },
  { key: 'status', label: 'Situação' },
  { key: 'joinedAt', label: 'Data de entrada' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]

const isMe = (member: TeamMember) => member.user_id === currentUserId

// The screen only avoids a useless click: the permission is decided by the API
const lockReason = (member: TeamMember) => memberLockReason(member, { id: currentUserId, isOwner: currentUserIsOwner })
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="COLUMNS"
      :rows="members"
      :row-key="(member: TeamMember) => member.id"
      caption="Membros da equipe"
      :loading="loading || busy"
      :row-muted="(member: TeamMember) => member.status === 'inactive'"
    >
      <template #cell-name="{ row }">
        <div class="flex items-center gap-3">
          <!-- Two tones: the primitive has no color per person (Team 04 D4) -->
          <BaseAvatar :name="row.name" size="sm" :tone="isMe(row) ? 'brand' : 'neutral'" />
          <!-- Long names and e-mails are cut (full text in the title): they would widen the whole table -->
          <div class="max-w-56 min-w-0">
            <p class="flex items-center gap-2">
              <span class="truncate font-semibold" :title="row.name" :class="row.status === 'inactive' ? 'text-text-body' : 'text-text'">{{ row.name }}</span>
              <BaseBadge v-if="row.is_owner" size="sm">Dono</BaseBadge>
              <BaseBadge v-if="isMe(row)" size="sm">Você</BaseBadge>
            </p>
            <p class="truncate text-xs text-text-muted" :title="row.email">{{ row.email }}</p>
          </div>
        </div>
      </template>
      <template #cell-role="{ row }">
        <MemberRoleBadge :role="row.role" :muted="row.status === 'inactive'" />
      </template>
      <template #cell-status="{ row }">
        <MemberStatusBadge :status="row.status" />
      </template>
      <template #cell-joinedAt="{ row }">
        <time :datetime="row.joined_at" class="text-xs font-medium text-text-muted">{{ formatJoinedAt(row.joined_at) }}</time>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <BaseIconButton v-if="lockReason(row)" :icon="Lock" :label="lockReason(row)!" disabled />
          <MemberActionsMenu
            v-else
            :member="row"
            :current-user-is-owner="currentUserIsOwner"
            :disabled="actionsDisabled"
            @request="(action, member) => emit('request', action, member)"
          />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar a equipe" :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else title="Nenhum colaborador encontrado" description="Ajuste a busca ou os filtros." as="h3">
          <template v-if="hasFilters" #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
