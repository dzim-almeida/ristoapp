<script setup lang="ts">
import { CalendarClock } from '@lucide/vue'

import { BaseAlert, BaseButton } from '@/shared/components'

// "Validade a revisar" of the admin (M01, count decision 140): the label of a correction expires
// before the new lot. The page opens the drawer
const { count } = defineProps<{ count: number }>()
const emit = defineEmits<{ open: [] }>()
</script>

<template>
  <BaseAlert data-part="expiry-review" tone="warning" :icon="CalendarClock">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <p class="font-semibold">{{ count === 1 ? '1 lote com validade a revisar' : `${count} lotes com validade a revisar` }}</p>
        <p>A etiqueta usada na correção da OP vence antes do lote novo.</p>
      </div>
      <BaseButton variant="secondary" size="sm" @click="emit('open')">Ver detalhes</BaseButton>
    </div>
  </BaseAlert>
</template>
