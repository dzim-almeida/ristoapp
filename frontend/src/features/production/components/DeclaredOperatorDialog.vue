<script setup lang="ts">
import { Printer } from '@lucide/vue'
import { ref, watch } from 'vue'

import { BaseButton, BaseDialog } from '@/shared/components'

import { useOperators } from '../composables/useOperators'
import type { OperatorIdentity } from '../types'
import OperatorStep from './OperatorStep.vue'

const { title, description, busy = false } = defineProps<{
  /** "Quem está reimprimindo?" */
  title: string
  description: string
  busy?: boolean
}>()

const open = defineModel<boolean>('open', { required: true })
// The name only, no PIN (decision 43): tapping it goes on
const emit = defineEmits<{ chosen: [identity: OperatorIdentity] }>()

const { operators, error, reload } = useOperators(open)
const operatorId = ref<string | null>(null)
// Forgotten at each closing (decision 50)
watch(open, (isOpen) => {
  if (isOpen) operatorId.value = null
})
</script>

<template>
  <!-- A declared write of one step on the device: the reprint of labels (Production 19) -->
  <BaseDialog v-model:open="open" :title="title" :description="description" :icon="Printer" size="md" :dismissible="!busy">
    <OperatorStep
      v-model="operatorId"
      :operators="operators"
      :load-error="error"
      mode="declared"
      hint="Tocar no nome imprime as etiquetas. Nenhum PIN é pedido."
      :busy="busy"
      @submit="emit('chosen', $event)"
      @retry="reload"
    />
    <template #footer>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Cancelar</BaseButton>
    </template>
  </BaseDialog>
</template>
