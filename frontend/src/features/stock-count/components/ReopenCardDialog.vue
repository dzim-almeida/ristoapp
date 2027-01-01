<script setup lang="ts">
// "Reabrir o grupo {nome}?" (Stock-Count 71): nothing is lost; the group has to be sent again.
import { RotateCcw } from '@lucide/vue'

import { BaseButton, BaseDialog } from '@/shared/components'

const { name, pending = false } = defineProps<{ name: string; pending?: boolean }>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [] }>()
</script>

<template>
  <BaseDialog v-model:open="open" :title="`Reabrir o grupo ${name}?`" description="As medições continuam salvas. Depois de corrigir, envie o grupo de novo." :icon="RotateCcw">
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="pending" @click="emit('confirm')">Reabrir grupo</BaseButton>
    </template>
  </BaseDialog>
</template>
