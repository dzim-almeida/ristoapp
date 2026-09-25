<script setup lang="ts">
import { CircleAlert } from '@lucide/vue'
import { computed, provide, useId } from 'vue'

import { FIELD_CONTEXT } from './field-context'

const props = defineProps<{
  label: string
  /** Text at the right of the label ("Mínimo de 8 caracteres"). */
  hint?: string
  /** Error message; when present the field is in error state. */
  error?: string
  /** Marks the field as required for screen readers. */
  required?: boolean
}>()

const slots = defineSlots<{
  /** The field itself (BaseInput, BasePasswordInput...). */
  default(): unknown
  /** Interactive element in place of the hint ("Esqueci minha senha"). */
  action?(): unknown
}>()

const baseId = useId()
const inputId = `${baseId}-input`
const hintId = `${baseId}-hint`
const errorId = `${baseId}-error`

const showHint = computed(() => Boolean(props.hint) && !slots.action)

provide(FIELD_CONTEXT, {
  inputId,
  describedBy: computed(
    () => [showHint.value && hintId, props.error && errorId].filter(Boolean).join(' ') || undefined,
  ),
  invalid: computed(() => Boolean(props.error)),
  required: computed(() => props.required),
})
</script>

<template>
  <div class="flex flex-col gap-2">
    <div class="flex items-center justify-between gap-3">
      <!-- Written normally, uppercased by CSS: screen readers read "E-mail", not letters -->
      <label :for="inputId" class="text-xs font-semibold tracking-wider text-text-body uppercase">
        {{ label }}
      </label>
      <slot v-if="$slots.action" name="action" />
      <span v-else-if="hint" :id="hintId" data-part="hint" class="text-xs text-text-muted">
        {{ hint }}
      </span>
    </div>

    <slot />

    <!-- No role="alert": the form focuses the first invalid field instead of
         announcing every error at once -->
    <p
      v-if="error"
      :id="errorId"
      data-part="error"
      class="flex items-start gap-1.5 text-sm text-danger"
    >
      <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <span>{{ error }}</span>
    </p>
  </div>
</template>
