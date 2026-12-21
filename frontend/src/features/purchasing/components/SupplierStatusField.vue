<script setup lang="ts">
import { computed } from 'vue'

import { BaseField, BaseSelect, type SelectOption } from '@/shared/components'

const { error, disabled = false } = defineProps<{
  /** Message of the server for the situation (the save inactivates and links together). */
  error?: string
  disabled?: boolean
}>()

const isActive = defineModel<boolean>('isActive', { required: true })

const OPTIONS: SelectOption[] = [
  { value: 'active', label: 'Ativo' },
  { value: 'inactive', label: 'Inativo' },
]

const choice = computed<string | null>({
  get: () => (isActive.value ? 'active' : 'inactive'),
  set: (value) => {
    // The select never offers an empty choice: null (a cleared value) leaves the situation as it is
    if (value !== null) isActive.value = value === 'active'
  },
})
</script>

<template>
  <div class="flex flex-col gap-1.5">
    <BaseField label="Situação" :error="error">
      <BaseSelect v-model="choice" :options="OPTIONS" :disabled="disabled" />
    </BaseField>
    <p class="text-2xs text-text-muted">
      Fornecedor inativo não aparece em novos vínculos nem em novas entradas. O histórico continua.
    </p>
  </div>
</template>
