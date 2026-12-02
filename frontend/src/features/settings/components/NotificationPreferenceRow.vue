<script setup lang="ts">
import { Lock } from '@lucide/vue'
import { useId } from 'vue'

import { BaseBadge } from '@/shared/components'

const props = defineProps<{
  title: string
  description: string
  enabled: boolean
  /** Always on: "Obrigatório" badge and a locked switch (Settings 06 §4.1). */
  mandatory: boolean
  /** Its PATCH is on the way. */
  saving?: boolean
}>()

const emit = defineEmits<{ toggle: [enabled: boolean] }>()

const titleId = useId()
const descriptionId = useId()

// aria-disabled instead of disabled: the locked switch stays focusable, so a screen reader
// still hears it is on and why (the description), as the disabled bell of the header
function onClick(): void {
  if (props.mandatory || props.saving) return
  emit('toggle', !props.enabled)
}
</script>

<template>
  <!-- Phone: the badge goes under the description; from sm, next to the switch -->
  <div
    class="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-2 rounded-xl border border-border bg-surface-muted px-4 py-3 sm:grid-cols-[1fr_auto_auto]"
  >
    <div class="flex min-w-0 flex-col gap-0.5">
      <p :id="titleId" class="text-sm font-semibold text-text">{{ title }}</p>
      <p :id="descriptionId" class="text-xs text-text-muted">{{ description }}</p>
    </div>
    <BaseBadge
      v-if="mandatory"
      tone="amber"
      shape="pill"
      :icon="Lock"
      class="col-start-1 row-start-2 justify-self-start sm:col-start-2 sm:row-start-1"
    >
      Obrigatório
    </BaseBadge>
    <!-- No switch in the design system yet: a button with the switch role (WAI-ARIA switch pattern) -->
    <button
      type="button"
      role="switch"
      :aria-checked="enabled"
      :aria-labelledby="titleId"
      :aria-describedby="descriptionId"
      :aria-disabled="mandatory || saving || undefined"
      :aria-busy="saving || undefined"
      data-part="switch"
      :class="[
        'relative col-start-2 row-span-2 inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors outline-none sm:col-start-3 sm:row-span-1 sm:row-start-1 motion-reduce:transition-none',
        'focus-visible:ring-4 focus-visible:ring-focus-ring',
        mandatory ? 'cursor-not-allowed bg-border-strong' : enabled ? 'bg-primary' : 'bg-text-muted',
        saving && 'cursor-wait opacity-70',
      ]"
      @click="onClick"
    >
      <span
        aria-hidden="true"
        :class="[
          'size-5 rounded-full bg-white shadow-sm transition-transform motion-reduce:transition-none',
          enabled ? 'translate-x-5.5' : 'translate-x-0.5',
        ]"
      />
    </button>
  </div>
</template>
