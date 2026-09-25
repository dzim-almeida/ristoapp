<script setup lang="ts">
import { Check, CircleAlert } from '@lucide/vue'
import { useId } from 'vue'

withDefaults(
  defineProps<{
    /** Error message (e.g. terms not accepted). */
    error?: string
    disabled?: boolean
  }>(),
  { disabled: false },
)

const model = defineModel<boolean>({ default: false })

defineSlots<{
  /** Label text; may contain links, which keep working without toggling the box. */
  default(): unknown
}>()

const errorId = `${useId()}-error`
</script>

<template>
  <div class="flex flex-col gap-1">
    <!-- Native checkbox: keyboard (space), screen readers and form submission for free.
         The label is 44 px tall so the 16 px box stays easy to hit on kitchen tablets. -->
    <label
      :class="[
        'inline-flex min-h-11 items-center gap-3 text-sm text-text-body',
        disabled ? 'cursor-not-allowed opacity-60' : 'cursor-pointer',
      ]"
    >
      <span class="relative flex size-4 shrink-0">
        <input
          v-model="model"
          type="checkbox"
          :disabled="disabled"
          :aria-invalid="error ? true : undefined"
          :aria-describedby="error ? errorId : undefined"
          :class="[
            'peer size-4 cursor-[inherit] appearance-none rounded border bg-surface transition-colors',
            'checked:border-primary checked:bg-primary',
            'focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
            error ? 'border-danger' : 'border-border-control',
          ]"
        />
        <Check
          class="pointer-events-none absolute inset-0 hidden size-4 p-0.5 text-white peer-checked:block"
          :stroke-width="3"
          aria-hidden="true"
        />
      </span>
      <span><slot /></span>
    </label>

    <p v-if="error" :id="errorId" data-part="error" class="flex items-start gap-1.5 text-sm text-danger">
      <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <span>{{ error }}</span>
    </p>
  </div>
</template>
