<script setup lang="ts">
import { computed, ref, useTemplateRef, watch } from 'vue'

import { BaseDrawer, BasePopover } from '@/shared/components'
import { usePhone } from '@/shared/composables/useScreen'

import type { PeriodChoice, Periods } from '../../types'
import PeriodButton from './PeriodButton.vue'
import PeriodCustom from './PeriodCustom.vue'
import PeriodOptions from './PeriodOptions.vue'

/** Without periods: loading. */
const { periods } = defineProps<{ periods: Periods | undefined }>()
const emit = defineEmits<{ select: [choice: PeriodChoice] }>()

const isPhone = usePhone()
const wanted = ref(false)
const open = computed({
  get: () => wanted.value && periods !== undefined,
  set: (value) => (wanted.value = value && periods !== undefined),
})

const step = ref<'list' | 'custom'>('list')
const cameBack = ref(false)
watch(open, (isOpen) => {
  if (!isOpen) return
  step.value = 'list'
  cameBack.value = false
})

function backToList(): void {
  cameBack.value = true
  step.value = 'list'
}

function choose(choice: PeriodChoice): void {
  open.value = false
  emit('select', choice)
}

// The panel of the phone has no trigger of its own to give the focus back to
const button = useTemplateRef<InstanceType<typeof PeriodButton>>('button')
function focusButton(event: Event): void {
  event.preventDefault()
  ;(button.value?.$el as HTMLElement | undefined)?.focus()
}

/** Fixed under the list of the phone: the note, or the summary with the buttons. */
const footer = ref<HTMLElement | null>(null)
</script>

<template>
  <div class="max-w-full min-w-0 max-sm:w-full">
    <template v-if="isPhone">
      <PeriodButton ref="button" :selected="periods?.selected" :aria-expanded="open" @click="open = true" />
      <BaseDrawer v-model:open="open" title="Período" variant="panel" side="bottom" @close-auto-focus="focusButton">
        <div v-if="footer && periods" class="-mx-3 -my-2">
          <PeriodOptions v-if="step === 'list'" :periods :focus-custom="cameBack" :note-target="footer" @select="choose" @custom="step = 'custom'" />
          <PeriodCustom v-else :periods :footer-target="footer" @apply="choose" @back="backToList" />
        </div>
        <template #footer><div ref="footer" /></template>
      </BaseDrawer>
    </template>
    <BasePopover v-else v-model:open="open" label="Período">
      <template #trigger><PeriodButton :selected="periods?.selected" /></template>
      <template v-if="periods">
        <PeriodOptions v-if="step === 'list'" :periods :focus-custom="cameBack" @select="choose" @custom="step = 'custom'" />
        <PeriodCustom v-else :periods @apply="choose" @back="backToList" />
      </template>
    </BasePopover>
  </div>
</template>
