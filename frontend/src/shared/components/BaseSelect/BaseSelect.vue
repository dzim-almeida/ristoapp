<script setup lang="ts">
import { Check, ChevronDown } from '@lucide/vue'
import {
  SelectContent,
  SelectIcon,
  SelectItem,
  SelectItemIndicator,
  SelectItemText,
  SelectPortal,
  SelectRoot,
  SelectTrigger,
  SelectValue,
  SelectViewport,
} from 'reka-ui'
import { computed, inject, type Component } from 'vue'

import { menuItemClasses } from '../BaseDropdownMenu/menu-styles'
import { FIELD_CONTEXT } from '../BaseField/field-context'

export interface SelectOption {
  /** null = "all" / no filter, a regular option ("Todos os Cargos"). */
  value: string | null
  label: string
  /** Focusable with the arrows, never selected (UI-04 §8). */
  disabled?: boolean
}

const {
  options,
  placeholder,
  label,
  leadingIcon,
  invalid = false,
  disabled = false,
} = defineProps<{
  options: SelectOption[]
  /** Shown while the value is null and no option stands for null. */
  placeholder?: string
  /** Accessible name when there is no BaseField around (filters). */
  label?: string
  leadingIcon?: Component
  invalid?: boolean
  disabled?: boolean
}>()

const model = defineModel<string | null>({ default: null })

// reka-ui keeps '' for "no value" (placeholder): null becomes a reserved value instead
const NULL_VALUE = '__null__'

const field = inject(FIELD_CONTEXT, null)

const hasNullOption = computed(() => options.some((option) => option.value === null))
const disabledValues = computed(
  () => new Set(options.filter((option) => option.disabled).map((option) => toInner(option.value))),
)

function toInner(value: string | null): string {
  return value ?? NULL_VALUE
}

const inner = computed<string | undefined>({
  get: () => (model.value === null && !hasNullOption.value ? undefined : toInner(model.value)),
  set: (value) => {
    if (value === undefined || disabledValues.value.has(value)) return
    model.value = value === NULL_VALUE ? null : value
  },
})

const isInvalid = computed(() => invalid || Boolean(field?.invalid.value))

// A disabled option stays reachable by the arrows: reka-ui skips items with data-disabled
function onSelect(event: Event, option: SelectOption): void {
  if (option.disabled) event.preventDefault()
}
</script>

<template>
  <div>
    <!-- reka-ui's root has no element: this one takes the positioning classes -->
    <SelectRoot v-model="inner" :disabled="disabled">
      <!-- Same look as BaseInput: 44 px, rounded-xl, the same states (UI-01 §10.4). The
           placeholder is real text here (not ::placeholder): text-muted keeps 4.5:1 -->
      <SelectTrigger
        :id="field?.inputId"
        :aria-label="label"
        :aria-invalid="isInvalid || undefined"
        :aria-describedby="field?.describedBy.value"
        :aria-required="field?.required.value || undefined"
        :class="[
          'relative flex h-11 w-full items-center gap-2 rounded-xl border bg-surface-muted pr-10 text-left text-sm text-text shadow-field outline-none transition-colors',
          'focus-visible:bg-surface focus-visible:ring-4 data-placeholder:text-text-muted',
          'disabled:cursor-not-allowed disabled:bg-surface-subtle disabled:text-text-muted',
          leadingIcon ? 'pl-10' : 'pl-3.5',
          isInvalid
            ? 'border-danger focus-visible:ring-danger-ring'
            : 'border-border hover:border-border-strong focus-visible:border-focus-border focus-visible:ring-focus-ring',
        ]"
      >
        <component
          :is="leadingIcon"
          v-if="leadingIcon"
          :class="['pointer-events-none absolute top-1/2 left-3.5 size-4.5 -translate-y-1/2', isInvalid ? 'text-danger' : 'text-placeholder']"
          aria-hidden="true"
        />
        <SelectValue :placeholder="placeholder" class="min-w-0 flex-1 truncate" />
        <SelectIcon as-child>
          <ChevronDown class="pointer-events-none absolute top-1/2 right-3.5 size-4.5 -translate-y-1/2 text-text-muted" aria-hidden="true" />
        </SelectIcon>
      </SelectTrigger>

      <SelectPortal>
        <SelectContent
          position="popper"
          :side-offset="8"
          :collision-padding="8"
          :class="[
            'z-50 max-h-(--reka-select-content-available-height) min-w-(--reka-select-trigger-width) overflow-y-auto',
            'rounded-xl border border-border bg-surface p-1.5 shadow-popover outline-none',
            'origin-(--reka-select-content-transform-origin) data-[state=closed]:animate-popover-out data-[state=open]:animate-popover-in motion-reduce:animate-none',
          ]"
        >
          <SelectViewport>
            <SelectItem
              v-for="option in options"
              :key="toInner(option.value)"
              as-child
              :value="toInner(option.value)"
              :text-value="option.label"
              @select="onSelect($event, option)"
            >
              <!-- Same highlight as the menu items, one style for keyboard and mouse (UI-02 revision 5) -->
              <div :aria-disabled="option.disabled || undefined" :class="menuItemClasses">
                <SelectItemText class="min-w-0 flex-1 truncate">{{ option.label }}</SelectItemText>
                <SelectItemIndicator as-child>
                  <Check class="size-4 shrink-0 text-primary" aria-hidden="true" />
                </SelectItemIndicator>
              </div>
            </SelectItem>
          </SelectViewport>
        </SelectContent>
      </SelectPortal>
    </SelectRoot>
  </div>
</template>
