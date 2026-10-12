<script setup lang="ts">
import { computed, inject, useAttrs } from 'vue'

import { FIELD_CONTEXT } from '../BaseField/field-context'

// Same contract as BaseInput: native attributes (maxlength, placeholder, name...) reach the
// <textarea>; class and style stay on the root (positioning).
defineOptions({ inheritAttrs: false })

const props = withDefaults(
  defineProps<{
    /** Visible lines; the user can still resize vertically. */
    rows?: number
    /** Shows "N/max" under the field; needs the native maxlength. */
    counter?: boolean
    invalid?: boolean
    disabled?: boolean
    readonly?: boolean
  }>(),
  { rows: 3, counter: false, invalid: false, disabled: false, readonly: false },
)

const model = defineModel<string>()

const attrs = useAttrs()
const field = inject(FIELD_CONTEXT, null)

const rootAttrs = computed(() => ({ class: attrs.class, style: attrs.style }))
const textareaAttrs = computed(() => {
  const { class: _class, style: _style, ...rest } = attrs
  return rest
})

const isInvalid = computed(() => props.invalid || Boolean(field?.invalid.value))
const textareaId = computed(() => (attrs.id as string | undefined) ?? field?.inputId)
const describedBy = computed(
  () =>
    [field?.describedBy.value, attrs['aria-describedby'] as string | undefined]
      .filter(Boolean)
      .join(' ') || undefined,
)
const maxLength = computed(() => {
  const value = attrs.maxlength ?? attrs.maxLength
  return value === undefined || value === null ? undefined : Number(value)
})
</script>

<template>
  <div v-bind="rootAttrs" class="flex flex-col gap-1.5">
    <textarea
      v-bind="textareaAttrs"
      :id="textareaId"
      v-model="model"
      :rows="rows"
      :disabled="disabled"
      :readonly="readonly"
      :aria-invalid="isInvalid || undefined"
      :aria-describedby="describedBy"
      :aria-required="field?.required.value || undefined"
      :class="[
        'min-h-20 w-full resize-y rounded-xl border bg-surface-muted px-3.5 py-3 text-base text-text shadow-field outline-none transition-colors',
        'placeholder:text-placeholder focus-visible:bg-surface focus-visible:ring-4',
        'disabled:cursor-not-allowed disabled:bg-surface-subtle disabled:text-text-muted',
        isInvalid
          ? 'border-danger focus-visible:ring-danger-ring'
          : 'border-border hover:border-border-strong focus-visible:border-focus-border focus-visible:ring-focus-ring disabled:hover:border-border',
      ]"
    />
    <!-- Not announced on every key: the native maxlength already tells the limit -->
    <span v-if="counter && maxLength !== undefined" class="self-end text-xs text-text-muted tabular-nums">
      {{ model?.length ?? 0 }}/{{ maxLength }}
    </span>
  </div>
</template>
