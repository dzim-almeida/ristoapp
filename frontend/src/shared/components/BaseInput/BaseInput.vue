<script setup lang="ts">
import type { MaskInputOptions } from 'maska'
import { vMaska } from 'maska/vue'
import { computed, inject, useAttrs, type Component } from 'vue'

import { FIELD_CONTEXT } from '../BaseField/field-context'

// Native attributes (autocomplete, inputmode, name, placeholder...) must reach the
// <input>, not the wrapper <div>. Only class/style stay on the wrapper (positioning).
defineOptions({ inheritAttrs: false })

const props = withDefaults(
  defineProps<{
    type?: 'text' | 'email' | 'tel' | 'password' | 'search' | 'url' | 'number'
    /** Decorative icon at the left. */
    leadingIcon?: Component
    /** maska mask; applied to the <input> itself (a directive on the component would hit the wrapper). */
    mask?: string | MaskInputOptions
    /** Monospace font (CNPJ, UI-01 D12). */
    monospace?: boolean
    /** Forces the error state outside a BaseField. */
    invalid?: boolean
    disabled?: boolean
    readonly?: boolean
    /**
     * Room kept at the right for the trailing slot, so the typed text never runs under
     * it: icon (48 px, the eye of BasePasswordInput) or wide (112 px, a badge).
     */
    trailingSpace?: 'icon' | 'wide'
    /** Text alignment inside the field: end for short numeric fields (UI-05, BaseDecimalInput). */
    align?: 'start' | 'end'
  }>(),
  {
    type: 'text',
    monospace: false,
    invalid: false,
    disabled: false,
    readonly: false,
    trailingSpace: 'icon',
    align: 'start',
  },
)

const model = defineModel<string>()

defineSlots<{
  /** Element at the right inside the field (the eye of BasePasswordInput). */
  trailing?(): unknown
}>()

const attrs = useAttrs()
const field = inject(FIELD_CONTEXT, null)

const wrapperAttrs = computed(() => ({ class: attrs.class, style: attrs.style }))
const inputAttrs = computed(() => {
  const { class: _class, style: _style, ...rest } = attrs
  return rest
})

const isInvalid = computed(() => props.invalid || Boolean(field?.invalid.value))
const inputId = computed(() => (attrs.id as string | undefined) ?? field?.inputId)
const describedBy = computed(
  () =>
    [field?.describedBy.value, attrs['aria-describedby'] as string | undefined]
      .filter(Boolean)
      .join(' ') || undefined,
)
</script>

<template>
  <div v-bind="wrapperAttrs" class="relative">
    <component
      :is="leadingIcon"
      v-if="leadingIcon"
      :class="[
        'pointer-events-none absolute top-1/2 left-3.5 size-4.5 -translate-y-1/2',
        isInvalid ? 'text-danger' : 'text-placeholder',
      ]"
      aria-hidden="true"
    />

    <input
      v-bind="inputAttrs"
      :id="inputId"
      v-model="model"
      v-maska="mask"
      :type="type"
      :disabled="disabled"
      :readonly="readonly"
      :aria-invalid="isInvalid || undefined"
      :aria-describedby="describedBy"
      :aria-required="field?.required.value || undefined"
      :class="[
        'h-11 w-full rounded-xl border bg-surface-muted text-base text-text shadow-field outline-none transition-colors',
        'placeholder:text-placeholder focus-visible:bg-surface focus-visible:ring-4',
        'disabled:cursor-not-allowed disabled:bg-surface-subtle disabled:text-text-muted',
        leadingIcon ? 'pl-10' : 'pl-3.5',
        $slots.trailing ? { icon: 'pr-12', wide: 'pr-28' }[trailingSpace] : 'pr-3.5',
        isInvalid
          ? 'border-danger focus-visible:ring-danger-ring'
          : 'border-border hover:border-border-strong focus-visible:border-focus-border focus-visible:ring-focus-ring disabled:hover:border-border',
        monospace && 'font-mono',
        align === 'end' && 'text-right',
      ]"
    />

    <div v-if="$slots.trailing" class="absolute inset-y-0 right-0 flex items-center pr-0.5">
      <slot name="trailing" />
    </div>
  </div>
</template>
