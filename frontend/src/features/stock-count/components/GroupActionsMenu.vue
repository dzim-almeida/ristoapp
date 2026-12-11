<script setup lang="ts">
import { EllipsisVertical, Pencil, Power, PowerOff } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { GROUP_EDIT_ROUTE_NAME } from '../constants'
import type { GroupListEntry } from '../types'

const { group } = defineProps<{ group: GroupListEntry }>()
/** Inactivate (false) or reactivate (true), without a question: it undoes in one click (D6). */
const emit = defineEmits<{ setStatus: [group: GroupListEntry, isActive: boolean] }>()

const router = useRouter()
const canEdit = computed(() => router.hasRoute(GROUP_EDIT_ROUTE_NAME))
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações do grupo ${group.name}`" />
    </template>
    <BaseDropdownMenuItem v-if="canEdit" :icon="Pencil" :to="{ name: GROUP_EDIT_ROUTE_NAME, params: { groupId: group.id } }">
      Editar grupo
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="group.is_active" :icon="PowerOff" text-value="Inativar grupo" @select="emit('setStatus', group, false)">
      <span data-part="label">Inativar grupo</span>
      <!-- The hint of frame 5-1, always visible under the item (a group is never deleted) -->
      <span class="block text-2xs font-normal whitespace-normal text-text-muted">Grupos usados em contagens só podem ser inativados.</span>
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-else :icon="Power" @select="emit('setStatus', group, true)">Reativar grupo</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
