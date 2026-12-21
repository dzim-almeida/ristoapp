<script setup lang="ts">
import { Save } from '@lucide/vue'
import { computed } from 'vue'

import { BaseActionBar, BaseButton } from '@/shared/components'

const { changeCount, saving = false } = defineProps<{
  changeCount: number
  saving?: boolean
}>()

const emit = defineEmits<{ discard: []; save: [] }>()

const text = computed(() => {
  if (changeCount === 0) return 'Nenhuma alteração para salvar'
  return changeCount === 1 ? '1 alteração pendente' : `${changeCount} alterações pendentes`
})
const disabled = computed(() => changeCount === 0 || saving)
</script>

<template>
  <BaseActionBar label="Ações do fornecedor">
    <template #status>{{ text }}</template>
    <template #end>
      <BaseButton variant="secondary" size="sm" :disabled="disabled" @click="emit('discard')">Descartar alterações</BaseButton>
      <BaseButton size="sm" :leading-icon="Save" :disabled="disabled" :loading="saving" @click="emit('save')">Salvar alterações</BaseButton>
    </template>
  </BaseActionBar>
</template>
