<script setup lang="ts">
import { computed, useId } from 'vue'

import { BaseSegmentedControl, type SegmentedOption } from '@/shared/components'

const { error, disabled = false } = defineProps<{
  /** Message of the server for the situation (the save inactivates and links together). */
  error?: string
  disabled?: boolean
}>()

const isActive = defineModel<boolean>('isActive', { required: true })

const OPTIONS: SegmentedOption[] = [
  { value: 'active', label: 'Ativo' },
  { value: 'inactive', label: 'Inativo' },
]

const choice = computed({
  get: () => (isActive.value ? 'active' : 'inactive'),
  set: (value: string) => (isActive.value = value === 'active'),
})

const hintId = useId()
</script>

<template>
  <div class="flex flex-col gap-2">
    <p class="text-xs font-semibold tracking-wider text-text-body uppercase">Situação</p>
    <div>
      <BaseSegmentedControl v-model="choice" :options="OPTIONS" legend="Situação" :disabled="disabled" :aria-describedby="hintId" />
    </div>
    <p :id="hintId" class="text-2xs text-text-muted">
      Fornecedor inativo não aparece em novos vínculos nem em novas entradas. O histórico continua.
    </p>
    <p v-if="error" role="alert" class="text-sm text-danger">{{ error }}</p>
  </div>
</template>
