<script setup lang="ts">
import { Ban, EllipsisVertical, UserRoundCog } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { Execution } from '../types'

const { execution, isAdmin, isResponsible } = defineProps<{
  execution: Pick<Execution, 'code' | 'status'>
  isAdmin: boolean
  isResponsible: boolean
}>()

const emit = defineEmits<{ assign: []; cancel: [] }>()

// While not concluded (§9.2): the admin assumes, assigns and cancels; the stockist cancels only his own
const open = computed(() => ['draft', 'in_progress', 'awaiting_validation'].includes(execution.status))
const canAssign = computed(() => isAdmin)
const canCancel = computed(() => isAdmin || isResponsible)
const visible = computed(() => open.value && (canAssign.value || canCancel.value))
</script>

<template>
  <BaseDropdownMenu v-if="visible" align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações da contagem ${execution.code}`" data-part="execution-menu" />
    </template>
    <BaseDropdownMenuItem v-if="canAssign" :icon="UserRoundCog" @select="emit('assign')">Assumir ou atribuir</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="canCancel" :icon="Ban" @select="emit('cancel')">Cancelar contagem</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
