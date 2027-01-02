<script setup lang="ts">
import { EllipsisVertical, KeyRound, Pencil, Trash2, UserCheck, UserX } from '@lucide/vue'
import { computed } from 'vue'

import {
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuRadioGroup,
  BaseDropdownMenuRadioItem,
  BaseDropdownMenuSeparator,
  BaseIconButton,
} from '@/shared/components'

import type { MemberAction, MemberRole, TeamMember } from '../types'
import { assignableRoles, ROLE_PRESENTATION } from './role-presentation'

const {
  member,
  currentUserIsOwner = false,
  disabled = false,
} = defineProps<{
  member: TeamMember
  /** Only the owner offers the admin role (Team 07 §4). */
  currentUserIsOwner?: boolean
  /** Another action is running (Team 04 §10). */
  disabled?: boolean
}>()

// The menu only asks: the screen confirms and calls the API (rule §2)
const emit = defineEmits<{ request: [action: MemberAction, member: TeamMember] }>()

const roles = computed(() => assignableRoles(currentUserIsOwner))

function changeRole(role: string | undefined): void {
  if (role && role !== member.role) emit('request', { kind: 'change-role', role: role as MemberRole }, member)
}
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${member.name}`" :disabled="disabled" />
    </template>

    <BaseDropdownMenuItem :icon="Pencil" @select="emit('request', { kind: 'edit' }, member)">Editar dados</BaseDropdownMenuItem>
    <!-- Also for inactive members: the password is ready when they come back (Team 05 D7) -->
    <BaseDropdownMenuItem :icon="KeyRound" @select="emit('request', { kind: 'reset-password' }, member)">
      Gerar nova senha provisória
    </BaseDropdownMenuItem>

    <!-- An inactive member is reactivated before changing the role (Team 04 D7) -->
    <template v-if="member.status !== 'inactive'">
      <BaseDropdownMenuSeparator />
      <BaseDropdownMenuRadioGroup label="Cargo" :model-value="member.role" @update:model-value="changeRole">
        <BaseDropdownMenuRadioItem v-for="role in roles" :key="role" :value="role" :icon="ROLE_PRESENTATION[role].icon">
          {{ ROLE_PRESENTATION[role].label }}
        </BaseDropdownMenuRadioItem>
      </BaseDropdownMenuRadioGroup>
    </template>

    <BaseDropdownMenuSeparator />
    <BaseDropdownMenuItem v-if="member.status === 'inactive'" :icon="UserCheck" @select="emit('request', { kind: 'reactivate' }, member)">
      Reativar acesso
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-else :icon="UserX" @select="emit('request', { kind: 'deactivate' }, member)">
      Desativar acesso
    </BaseDropdownMenuItem>
    <!-- Only who never did the first access is deleted (team agreement, decision 13) -->
    <BaseDropdownMenuItem v-if="member.status === 'pending'" :icon="Trash2" @select="emit('request', { kind: 'delete' }, member)">
      Excluir
    </BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
