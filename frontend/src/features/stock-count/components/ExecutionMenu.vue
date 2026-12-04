<script setup lang="ts">
import { Ban, ClipboardPlus, EllipsisVertical, Undo2, UserRoundCog } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { Execution } from '../types'

const { execution, isAdmin, isResponsible } = defineProps<{
  execution: Pick<Execution, 'code' | 'status'> & Partial<Pick<Execution, 'reversed_at' | 'corrected_by'>>
  isAdmin: boolean
  isResponsible: boolean
}>()

const emit = defineEmits<{ assign: []; cancel: []; correct: []; reverse: [] }>()

// While not concluded (§9.2): the admin assumes, assigns and cancels; the stockist cancels only his own
const open = computed(() => ['draft', 'in_progress', 'awaiting_validation'].includes(execution.status))
const canAssign = computed(() => open.value && isAdmin)
const canCancel = computed(() => open.value && (isAdmin || isResponsible))
// A completed count (F13; Stock-Count 20 §9.1): the correction once, the reversal until it is reversed
const completed = computed(() => execution.status === 'completed' && isAdmin)
const canCorrect = computed(() => completed.value && !execution.corrected_by)
const canReverse = computed(() => completed.value && !execution.reversed_at)
const visible = computed(() => canAssign.value || canCancel.value || canCorrect.value || canReverse.value)
</script>

<template>
  <BaseDropdownMenu v-if="visible" align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações da contagem ${execution.code}`" data-part="execution-menu" />
    </template>
    <BaseDropdownMenuItem v-if="canAssign" :icon="UserRoundCog" @select="emit('assign')">Assumir ou atribuir</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="canCancel" :icon="Ban" @select="emit('cancel')">Cancelar contagem</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="canCorrect" :icon="ClipboardPlus" @select="emit('correct')">Contagem corretiva</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="canReverse" :icon="Undo2" @select="emit('reverse')">Estornar contagem</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
