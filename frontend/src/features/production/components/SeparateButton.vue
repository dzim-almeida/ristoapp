<script setup lang="ts">
import { ScanLine } from '@lucide/vue'
import { ref } from 'vue'

import { BaseButton } from '@/shared/components'

import SeparateDialog from './SeparateDialog.vue'

// "Separar insumo" beside "Nova Produção" in the pages of Produções (Production 09 §1)
const emit = defineEmits<{ separated: [message: string] }>()

const open = ref(false)
</script>

<template>
  <BaseButton variant="secondary" :leading-icon="ScanLine" class="w-full shrink-0 sm:w-auto" @click="open = true">Separar insumo</BaseButton>
  <SeparateDialog v-model:open="open" @separated="emit('separated', $event)" />
</template>
