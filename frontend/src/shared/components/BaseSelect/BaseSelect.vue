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
  SelectSeparator,
  SelectTrigger,
  SelectValue,
  SelectViewport,
} from 'reka-ui'
import { computed, inject, nextTick, ref, type Component } from 'vue'

import { menuItemClasses } from '../BaseDropdownMenu/menu-styles'
import { FIELD_CONTEXT } from '../BaseField/field-context'

export interface SelectOption {
  /** null = "all" / no filter, a regular option ("Todos os Cargos"). */
  value: string | null
  label: string
  /** Focusable with the arrows, never selected (UI-04 §8). */
  disabled?: boolean
}

/** A command at the end of the list ("+ Nova categoria"): it never becomes the value. */
export interface SelectAction {
  label: string
  icon?: Component
}

const {
  options,
  placeholder,
  label,
  leadingIcon,
  invalid = false,
  disabled = false,
  action,
  highlighted = false,
} = defineProps<{
  options: SelectOption[]
  /** Shown while the value is null and no option stands for null. */
  placeholder?: string
  /** Accessible name when there is no BaseField around (filters). */
  label?: string
  leadingIcon?: Component
  invalid?: boolean
  disabled?: boolean
  action?: SelectAction
  /** A filter in use: red border and value text on white (UI-04 revision 6). */
  highlighted?: boolean
}>()

const emit = defineEmits<{ action: [] }>()

const model = defineModel<string | null>({ default: null })

// reka-ui keeps '' for "no value" (placeholder): null becomes a reserved value instead
const NULL_VALUE = '__null__'
// Value of the action item: reka-ui needs one, the model never receives it
const ACTION_VALUE = '__action__'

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

// reka-ui reads the label from the list once: one with a count ("A ligar (169)") would stay old
const currentLabel = computed(() => (inner.value === undefined ? undefined : options.find((option) => toInner(option.value) === inner.value)?.label))

const isInvalid = computed(() => invalid || Boolean(field?.invalid.value))

// A disabled option stays reachable by the arrows: reka-ui skips items with data-disabled
function onSelect(event: Event, option: SelectOption): void {
  if (option.disabled) event.preventDefault()
}

const open = ref(false)
let actionPending = false

// The action keeps the value and closes the list by hand. It is emitted only after the
// list gives the focus back to the trigger, so a dialog opened by it returns the focus there
function onAction(event: Event): void {
  event.preventDefault()
  actionPending = true
  open.value = false
}

function onCloseAutoFocus(): void {
  if (!actionPending) return
  actionPending = false
  void nextTick(() => emit('action'))
}
</script>

<template>
  <div>
    <!-- reka-ui's root has no element: this one takes the positioning classes -->
    <SelectRoot v-model="inner" v-model:open="open" :disabled="disabled">
      <!-- Same look as BaseInput: 44 px, rounded-xl, the same states (UI-01 §10.4). The
           placeholder is real text here (not ::placeholder): text-muted keeps 4.5:1 -->
      <SelectTrigger
        :id="field?.inputId"
        :aria-label="label"
        :aria-invalid="isInvalid || undefined"
        :aria-describedby="field?.describedBy.value"
        :aria-required="field?.required.value || undefined"
        :data-highlighted="highlighted || undefined"
        :class="[
          // The text color goes with the state below: text-text here would win over the red of
          // a highlighted filter in the generated CSS
          'relative flex h-11 w-full items-center gap-2 rounded-xl border bg-surface-muted pr-10 text-left text-sm shadow-field outline-none transition-colors',
          'focus-visible:bg-surface focus-visible:ring-4 data-placeholder:text-text-muted',
          'disabled:cursor-not-allowed disabled:bg-surface-subtle disabled:text-text-muted',
          leadingIcon ? 'pl-10' : 'pl-3.5',
          isInvalid
            ? 'border-danger text-text focus-visible:ring-danger-ring'
            : highlighted
              ? // Border and value in the same red (primary, 4.83:1 on white), UI-04 revision 6
                'border-primary bg-surface font-medium text-primary hover:border-primary-hover focus-visible:ring-focus-ring'
              : 'border-border text-text hover:border-border-strong focus-visible:border-focus-border focus-visible:ring-focus-ring',
        ]"
      >
        <component
          :is="leadingIcon"
          v-if="leadingIcon"
          :class="['pointer-events-none absolute top-1/2 left-3.5 size-4.5 -translate-y-1/2', isInvalid ? 'text-danger' : 'text-placeholder']"
          aria-hidden="true"
        />
        <SelectValue v-slot="{ selectedLabel }" :placeholder="placeholder" class="min-w-0 flex-1 truncate">
          {{ currentLabel ?? (selectedLabel.join(', ') || placeholder) }}
        </SelectValue>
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
          @close-auto-focus="onCloseAutoFocus"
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
            <template v-if="action">
              <SelectSeparator data-part="action-separator" class="-mx-1.5 my-1.5 h-px bg-divider" />
              <SelectItem as-child :value="ACTION_VALUE" :text-value="action.label" @select="onAction">
                <!-- brand, not primary: 4.86:1 on the highlight too (as menu-styles). Important
                     because menuItemClasses already sets text-text, which would win -->
                <div :class="[menuItemClasses, 'font-semibold text-brand!']">
                  <component :is="action.icon" v-if="action.icon" class="size-4 shrink-0" aria-hidden="true" />
                  <SelectItemText class="min-w-0 flex-1 truncate">{{ action.label }}</SelectItemText>
                </div>
              </SelectItem>
            </template>
          </SelectViewport>
        </SelectContent>
      </SelectPortal>
    </SelectRoot>
  </div>
</template>
