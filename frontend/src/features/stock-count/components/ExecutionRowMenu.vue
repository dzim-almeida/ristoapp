<script setup lang="ts">
import { Ban, ClipboardPlus, EllipsisVertical, Eye, FileText, Undo2, UserRoundCog } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { REPORT_ROUTE_NAME, RESULT_ROUTE_NAME } from '../constants'
import type { ExecutionListEntry } from '../types'

/**
 * The three dots of a count row, the same in the table and in the phone card (ExecutionsTable).
 * The table decides who may do what; this menu only shows it and asks the view for the dialogs.
 */
const { execution, canAssign, canCancel, done } = defineProps<{
  execution: ExecutionListEntry
  /** An open count of the admin (§9.2). */
  canAssign: boolean
  /** An open count of the admin, or of the stockist who is its responsible (§9.2). */
  canCancel: boolean
  /** A completed count of the admin: result, report, correction and reversal (F13). */
  done: boolean
}>()

const emit = defineEmits<{
  assign: [execution: ExecutionListEntry]
  cancel: [execution: ExecutionListEntry]
  correct: [execution: ExecutionListEntry]
  reverse: [execution: ExecutionListEntry]
}>()

const router = useRouter()

const params = computed(() => ({ executionId: execution.id }))
// No item to a missing route (D4)
const resultRoute = computed(() =>
  router.hasRoute(RESULT_ROUTE_NAME) ? { name: RESULT_ROUTE_NAME, params: params.value } : undefined,
)
// A reversed count is no cut of CMV: it has no report
const reportRoute = computed(() =>
  !execution.reversed_at && router.hasRoute(REPORT_ROUTE_NAME)
    ? { name: REPORT_ROUTE_NAME, params: params.value }
    : undefined,
)
const visible = computed(() => done || canAssign || canCancel)
</script>

<template>
  <BaseDropdownMenu v-if="visible" align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações da contagem ${execution.code}`" data-part="row-menu" />
    </template>
    <BaseDropdownMenuItem v-if="canAssign" :icon="UserRoundCog" data-part="row-assign" @select="emit('assign', execution)"
      >Atribuir contagem</BaseDropdownMenuItem
    >
    <BaseDropdownMenuItem v-if="canCancel" :icon="Ban" data-part="row-cancel" @select="emit('cancel', execution)"
      >Cancelar contagem</BaseDropdownMenuItem
    >
    <template v-if="done">
      <BaseDropdownMenuItem v-if="resultRoute" :icon="Eye" :to="resultRoute">Ver resultado</BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-if="reportRoute" :icon="FileText" :to="reportRoute">Ver relatório</BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-if="!execution.corrected_by" :icon="ClipboardPlus" @select="emit('correct', execution)"
        >Contagem corretiva</BaseDropdownMenuItem
      >
      <BaseDropdownMenuItem v-if="!execution.reversed_at" :icon="Undo2" @select="emit('reverse', execution)"
        >Estornar contagem</BaseDropdownMenuItem
      >
    </template>
  </BaseDropdownMenu>
</template>
