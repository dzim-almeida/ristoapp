<script setup lang="ts">
// The actions of an open count, visible on the screen (pending item 6): assigning and cancelling no longer
// hide in the three dots. The correction and the reversal of a completed count stay in `ExecutionMenu`.
import { Ban, UserRoundCog } from '@lucide/vue'
import { computed } from 'vue'

import { BaseButton } from '@/shared/components'

import type { Execution } from '../types'

const { execution, isAdmin } = defineProps<{
  execution: Pick<Execution, 'code' | 'status'>
  isAdmin: boolean
}>()

const emit = defineEmits<{ assign: []; cancel: [] }>()

// While not concluded (§9.2): the admin assigns and cancels; the stockist does neither (Stock-Count 56 D7)
const open = computed(() => ['draft', 'in_progress', 'awaiting_validation'].includes(execution.status))
const canAssign = computed(() => open.value && isAdmin)
const canCancel = computed(() => open.value && isAdmin)
</script>

<template>
  <div v-if="canAssign || canCancel" data-part="execution-actions" class="flex flex-wrap items-center gap-3">
    <BaseButton v-if="canAssign" data-part="assign-action" variant="secondary" :leading-icon="UserRoundCog" @click="emit('assign')">Atribuir contagem</BaseButton>
    <BaseButton v-if="canCancel" data-part="cancel-action" variant="secondary" :leading-icon="Ban" @click="emit('cancel')">Cancelar contagem</BaseButton>
  </div>
</template>
