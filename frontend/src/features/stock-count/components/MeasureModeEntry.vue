<script setup lang="ts">
// The way into the measure mode, on top of the list of the group (Stock-Count 70 §5): phones only.
import { Smartphone } from '@lucide/vue'
import { onMounted, useTemplateRef } from 'vue'

import { BaseButton } from '@/shared/components'

const { missing, focused = false } = defineProps<{
  /** The items left to measure in the group. */
  missing: number
  /** The person just came back from the mode: the focus starts here. */
  focused?: boolean
}>()

const emit = defineEmits<{ enter: [] }>()

const root = useTemplateRef<HTMLElement>('root')
onMounted(() => {
  if (focused) root.value?.querySelector('button')?.focus({ preventScroll: true })
})
</script>

<template>
  <div ref="root" data-part="measure-mode-entry" class="flex flex-col gap-3 rounded-2xl border border-border/90 bg-surface p-4 shadow-field">
    <p class="text-sm text-text-body">
      {{ missing > 0 ? 'No celular é mais fácil medir um insumo por vez, com números grandes.' : 'Todos os insumos deste grupo já têm medição.' }}
    </p>
    <BaseButton block size="lg" :leading-icon="Smartphone" @click="emit('enter')">Medir um por vez</BaseButton>
  </div>
</template>
