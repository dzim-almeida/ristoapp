<script setup lang="ts">
// The way into the measure mode, right under the title of the group (Stock-Count 70 §5): phones only.
import { Smartphone } from '@lucide/vue'
import { onMounted, useTemplateRef } from 'vue'

import { BaseButton } from '@/shared/components'

const { focused = false } = defineProps<{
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
  <div ref="root" data-part="measure-mode-entry">
    <BaseButton block size="lg" :leading-icon="Smartphone" @click="emit('enter')">Medir um por vez</BaseButton>
  </div>
</template>
