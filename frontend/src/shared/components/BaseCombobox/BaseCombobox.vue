<script setup lang="ts">
import { Search, X } from '@lucide/vue'
import {
  ComboboxAnchor,
  ComboboxContent,
  ComboboxGroup,
  ComboboxInput,
  ComboboxItem,
  ComboboxLabel,
  ComboboxPortal,
  ComboboxRoot,
  ComboboxViewport,
} from 'reka-ui'
import { computed, inject, nextTick, ref, useTemplateRef, watch } from 'vue'

import { FIELD_CONTEXT } from '../BaseField/field-context'
import { menuItemClasses, menuLabelClasses } from '../BaseDropdownMenu/menu-styles'
import BaseSpinner from '../BaseSpinner/BaseSpinner.vue'

export interface ComboboxOption {
  value: string
  label: string
  /** Second line in the list ("Carnes · Saldo 45,5 kg"). */
  description?: string
  /** Header of the group the option belongs to; consecutive options share it (Sales 13). */
  group?: string
  /** Shown but not selectable ("Já adicionado"; Sales 13). */
  disabled?: boolean
}

const {
  modelValue,
  options,
  search,
  loading = false,
  placeholder,
  emptyText = 'Nenhum resultado.',
  hint,
  invalid = false,
  disabled = false,
  searchOnly = false,
} = defineProps<{
  modelValue: ComboboxOption | null
  options: ComboboxOption[]
  /** What the user typed; the screen searches with it (this component never calls the API, D2). */
  search: string
  loading?: boolean
  placeholder?: string
  /** Text of the empty list ("Nenhum insumo encontrado."). */
  emptyText?: string
  /** Text before the first search ("Digite ao menos 2 letras."). */
  hint?: string
  invalid?: boolean
  disabled?: boolean
  /**
   * Search and act (Sales 13): no choice stays in the field, the list opens without a term (the
   * screen hands over the first options) and the X clears the term.
   */
  searchOnly?: boolean
}>()

defineSlots<{
  /** The content of an option; the default is the label and the description. */
  option?: (props: { option: ComboboxOption }) => unknown
  /** Replaces the list (an error with "Tentar novamente"). */
  status?: () => unknown
}>()

const emit = defineEmits<{
  'update:modelValue': [option: ComboboxOption | null]
  'update:search': [term: string]
}>()

const field = inject(FIELD_CONTEXT, null)
const isInvalid = computed(() => invalid || Boolean(field?.invalid.value))
const open = ref(false)
const anchor = useTemplateRef<InstanceType<typeof ComboboxAnchor>>('anchor')
const root = useTemplateRef<{ highlightFirstItem?: () => void }>('root')

// reka-ui highlights the first option only when the list was empty before: a new term that swaps
// the options left the highlight on a removed one, and Enter did nothing (Sales 13, e2e check)
watch(
  () => options.map((option) => option.value).join('|'),
  async () => {
    if (!open.value) return
    await nextTick()
    root.value?.highlightFirstItem?.()
  },
)

const hasTerm = computed(() => search.trim().length > 0)
const showClear = computed(() => !disabled && (searchOnly ? hasTerm.value : Boolean(modelValue)))

interface OptionGroup {
  key: string
  label?: string
  options: ComboboxOption[]
}

/** Consecutive options with the same group header; options without one form a group without a header. */
const groups = computed<OptionGroup[]>(() => {
  const result: OptionGroup[] = []
  for (const option of options) {
    const last = result.at(-1)
    if (last && last.label === option.group) last.options.push(option)
    else result.push({ key: `${result.length}:${option.group ?? ''}`, label: option.group, options: [option] })
  }
  return result
})

function onSelect(option: unknown): void {
  emit('update:modelValue', (option as ComboboxOption | null | undefined) ?? null)
}

const displayValue = (option: unknown): string => (option as ComboboxOption | null)?.label ?? ''

function onType(term: string): void {
  // reka-ui writes the chosen label into the field after a selection: that is not typing
  if (modelValue && term === modelValue.label) return
  emit('update:search', term)
  // Typing over a chosen option starts a new search: the old choice no longer holds
  if (modelValue) emit('update:modelValue', null)
}

function clear(): void {
  if (!searchOnly) emit('update:modelValue', null)
  emit('update:search', '')
  anchor.value?.$el.querySelector('input')?.focus()
}
</script>

<template>
  <div>
    <!-- reka-ui's root has no element of its own: this one takes the positioning classes -->
    <!-- ignore-filter: the screen filters through the API and hands the options over (D2) -->
    <ComboboxRoot
      ref="root"
      v-model:open="open"
      :model-value="modelValue"
      by="value"
      ignore-filter
      :reset-search-term-on-blur="false"
      :open-on-click="searchOnly"
      :disabled="disabled"
      class="relative"
      @update:model-value="onSelect"
    >
      <!-- Same frame as BaseInput (UI-01 §10.4) -->
      <ComboboxAnchor ref="anchor" class="relative">
        <Search
          :class="[
            'pointer-events-none absolute top-1/2 left-3.5 size-4.5 -translate-y-1/2',
            isInvalid ? 'text-danger' : 'text-placeholder',
          ]"
          aria-hidden="true"
        />
        <!-- Search only: the field shows the term the screen holds, so adding an option clears it -->
        <ComboboxInput
          v-bind="searchOnly ? { modelValue: search } : {}"
          :id="field?.inputId"
          :display-value="displayValue"
          :placeholder="placeholder"
          :disabled="disabled"
          :aria-invalid="isInvalid || undefined"
          :aria-describedby="field?.describedBy.value"
          :aria-required="field?.required.value || undefined"
          :class="[
            'h-11 w-full rounded-xl border bg-surface-muted pl-10 text-base text-text shadow-field outline-none transition-colors',
            'placeholder:text-placeholder focus-visible:bg-surface focus-visible:ring-4',
            'disabled:cursor-not-allowed disabled:bg-surface-subtle disabled:text-text-muted',
            showClear ? 'pr-12' : 'pr-3.5',
            isInvalid
              ? 'border-danger focus-visible:ring-danger-ring'
              : 'border-border hover:border-border-strong focus-visible:border-focus-border focus-visible:ring-focus-ring disabled:hover:border-border',
          ]"
          @update:model-value="onType"
        />
        <div v-if="showClear" class="absolute inset-y-0 right-0 flex items-center pr-0.5">
          <!-- 36 px in the 44 px field, like the X of BaseInput -->
          <button
            type="button"
            :aria-label="searchOnly ? 'Limpar busca' : 'Limpar seleção'"
            class="mr-1 flex size-9 items-center justify-center rounded-lg text-text-muted transition-colors hover:bg-surface-subtle hover:text-text focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none motion-reduce:transition-none"
            @click="clear"
          >
            <X class="size-4" aria-hidden="true" />
          </button>
        </div>
      </ComboboxAnchor>

      <ComboboxPortal>
        <ComboboxContent
          position="popper"
          :side-offset="8"
          :collision-padding="8"
          :class="[
            'z-50 w-(--reka-combobox-trigger-width) rounded-xl border border-border bg-surface p-1.5 shadow-popover outline-none',
            'origin-(--reka-combobox-content-transform-origin) data-[state=closed]:animate-popover-out data-[state=open]:animate-popover-in motion-reduce:animate-none',
          ]"
        >
          <!-- Up to six items tall, then it scrolls -->
          <ComboboxViewport class="max-h-72 overflow-y-auto">
            <div v-if="$slots.status" data-part="status" class="px-3 py-3 text-sm text-text-muted">
              <slot name="status" />
            </div>
            <div v-else-if="loading" role="status" class="flex items-center gap-2 px-3 py-3 text-sm text-text-muted">
              <BaseSpinner size="sm" label="Buscando" />
              <span>Buscando...</span>
            </div>
            <p v-else-if="!hasTerm && !searchOnly" class="px-3 py-3 text-sm text-text-muted">
              {{ hint }}
            </p>
            <p v-else-if="options.length === 0" class="px-3 py-3 text-sm text-text-muted">
              {{ hasTerm ? emptyText : hint }}
            </p>
            <template v-else>
              <ComboboxGroup v-for="group in groups" :key="group.key">
                <ComboboxLabel v-if="group.label" :class="menuLabelClasses">{{ group.label }}</ComboboxLabel>
                <ComboboxItem
                  v-for="option in group.options"
                  :key="option.value"
                  :value="option"
                  :disabled="option.disabled"
                  as-child
                >
                  <!-- reka-ui marks only data-disabled: the attribute tells assistive technology too -->
                  <div :class="[menuItemClasses, 'py-2']" :aria-disabled="option.disabled || undefined">
                    <slot name="option" :option="option">
                      <div class="flex min-w-0 flex-1 flex-col">
                        <span class="truncate">{{ option.label }}</span>
                        <span v-if="option.description" data-part="description" class="truncate text-xs text-text-muted">
                          {{ option.description }}
                        </span>
                      </div>
                    </slot>
                  </div>
                </ComboboxItem>
              </ComboboxGroup>
            </template>
          </ComboboxViewport>
        </ComboboxContent>
      </ComboboxPortal>
    </ComboboxRoot>
  </div>
</template>
