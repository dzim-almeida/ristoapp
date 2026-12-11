<script setup lang="ts">
import { ClipboardPlus, EllipsisVertical, Undo2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { Execution } from '../types'

const { execution, isAdmin } = defineProps<{
  execution: Pick<Execution, 'code' | 'status'> & Partial<Pick<Execution, 'reversed_at' | 'corrected_by'>>
  isAdmin: boolean
}>()

const emit = defineEmits<{ correct: []; reverse: [] }>()

// A completed count (F13; Stock-Count 20 §9.1): the correction once, the reversal until it is reversed
const completed = computed(() => execution.status === 'completed' && isAdmin)
const canCorrect = computed(() => completed.value && !execution.corrected_by)
const canReverse = computed(() => completed.value && !execution.reversed_at)
const visible = computed(() => canCorrect.value || canReverse.value)
</script>

<template>
  <BaseDropdownMenu v-if="visible" align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações da contagem ${execution.code}`" data-part="execution-menu" />
    </template>
    <BaseDropdownMenuItem v-if="canCorrect" :icon="ClipboardPlus" @select="emit('correct')">Contagem corretiva</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="canReverse" :icon="Undo2" @select="emit('reverse')">Estornar contagem</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
