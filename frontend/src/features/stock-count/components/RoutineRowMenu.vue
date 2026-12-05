<script setup lang="ts">
import { CalendarX, EllipsisVertical, Eye, Pause, Pencil, Play } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { ROUTINE_EDIT_ROUTE_NAME, ROUTINE_ROUTE_NAME } from '../constants'
import type { RoutineListEntry } from '../types'

const { routine } = defineProps<{ routine: RoutineListEntry }>()
/** Pause or resume (PATCH /routines/{id}/status) and cancel the startable day: Stock-Count 09. */
const emit = defineEmits<{ toggleStatus: [routine: RoutineListEntry]; cancelDay: [routine: RoutineListEntry] }>()

const auth = useAuthStore()
const router = useRouter()

// The detail and the form arrive with Stock-Count 09: no item to a missing route (D4), and no menu
// without items. Only the admin manages routines (decision 13).
const hasDetail = computed(() => router.hasRoute(ROUTINE_ROUTE_NAME))
const hasEdit = computed(() => router.hasRoute(ROUTINE_EDIT_ROUTE_NAME))
const visible = computed(() => auth.hasRole('admin') && (hasDetail.value || hasEdit.value))
const params = computed(() => ({ routineId: routine.id }))
</script>

<template>
  <BaseDropdownMenu v-if="visible" align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações da rotina ${routine.name}`" />
    </template>
    <BaseDropdownMenuItem v-if="hasDetail" :icon="Eye" :to="{ name: ROUTINE_ROUTE_NAME, params }">Ver detalhes</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="hasEdit" :icon="Pencil" :to="{ name: ROUTINE_EDIT_ROUTE_NAME, params }">Editar rotina</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="hasDetail" :icon="routine.status === 'paused' ? Play : Pause" @select="emit('toggleStatus', routine)">
      {{ routine.status === 'paused' ? 'Retomar rotina' : 'Pausar rotina' }}
    </BaseDropdownMenuItem>
    <!-- Only the date that can be started, overdue or today (Stock-Count 09 D6) -->
    <BaseDropdownMenuItem v-if="hasDetail && routine.startable_date && !routine.open_execution" :icon="CalendarX" @select="emit('cancelDay', routine)">
      Cancelar o dia
    </BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
