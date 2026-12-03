<script setup lang="ts">
import { Ban, EllipsisVertical, Eye, FileText, Pencil } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { COUNT_RESULT_ROUTE_NAME } from '../constants'
import type { DeclaredLoss } from '../types'

/** The menu of a loss (H01): what each role may do with it. The tab opens the panel or the dialog. */
const { loss } = defineProps<{ loss: DeclaredLoss }>()

const emit = defineEmits<{ details: [loss: DeclaredLoss]; edit: [loss: DeclaredLoss]; cancel: [loss: DeclaredLoss] }>()

const auth = useAuthStore()
const router = useRouter()

// The API decides who may change it (decision 106); a cancelled one only shows
const canEdit = computed(() => loss.can_edit && loss.situation !== 'cancelled')
// The report of the count that explained it: the admin's (Stock-Count 12), when the route exists
const report = computed(() =>
  loss.count && auth.hasRole('admin') && router.hasRoute(COUNT_RESULT_ROUTE_NAME)
    ? { name: COUNT_RESULT_ROUTE_NAME, params: { executionId: loss.count.id } }
    : null,
)
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para a perda de ${loss.item.name}`" />
    </template>

    <BaseDropdownMenuItem :icon="Eye" @select="emit('details', loss)">Ver detalhes</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="canEdit" :icon="Pencil" @select="emit('edit', loss)">Corrigir</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="canEdit" :icon="Ban" @select="emit('cancel', loss)">Cancelar perda</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="report" :icon="FileText" :to="report">Ver relatório</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
