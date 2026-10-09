<script setup lang="ts">
import type { MaskInputOptions } from 'maska'
import { vMaska } from 'maska/vue'
import { X } from '@lucide/vue'
import { computed, inject, useAttrs, useTemplateRef, type Component } from 'vue'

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
    /** An X at the right clears the text while there is some (the searches, UI-01 revision 8). */
    clearable?: boolean
    /** Accessible name of the X: "Limpar busca". */
    clearLabel?: string
  }>(),
  {
    type: 'text',
    monospace: false,
    invalid: false,
    disabled: false,
    readonly: false,
    trailingSpace: 'icon',
    align: 'start',
    clearable: false,
    clearLabel: 'Limpar',
  },
)

const model = defineModel<string>()

const emit = defineEmits<{ clear: [] }>()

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

const inputElement = useTemplateRef<HTMLInputElement>('inputElement')
const showClear = computed(() => props.clearable && Boolean(model.value) && !props.disabled && !props.readonly)

// The text goes, the owner hears it (a search applies at once) and the focus stays in the field
function clear(): void {
  model.value = ''
  emit('clear')
  inputElement.value?.focus()
}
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
      ref="inputElement"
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
        $slots.trailing || clearable ? { icon: 'pr-12', wide: 'pr-28' }[trailingSpace] : 'pr-3.5',
        // The blue X of the browser leaves: the clearable fields draw their own
        type === 'search' && '[&::-webkit-search-cancel-button]:appearance-none',
        isInvalid
          ? 'border-danger focus-visible:ring-danger-ring'
          : 'border-border hover:border-border-strong focus-visible:border-focus-border focus-visible:ring-focus-ring disabled:hover:border-border',
        monospace && 'font-mono',
        align === 'end' && 'text-right',
      ]"
    />

    <div v-if="$slots.trailing || showClear" class="absolute inset-y-0 right-0 flex items-center pr-0.5">
      <slot name="trailing" />
      <!-- 36 px in the 44 px field, the look of the icon buttons (BaseIconButton ghost) -->
      <button
        v-if="showClear"
        type="button"
        :aria-label="clearLabel"
        class="mr-1 flex size-9 items-center justify-center rounded-lg text-text-muted transition-colors hover:bg-surface-subtle hover:text-text focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none motion-reduce:transition-none"
        @click="clear"
      >
        <X class="size-4" aria-hidden="true" />
      </button>
    </div>
  </div>
</template>
