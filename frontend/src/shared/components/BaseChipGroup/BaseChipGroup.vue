<script setup lang="ts">
import { ToggleGroupItem, ToggleGroupRoot, type AcceptableValue } from 'reka-ui'

export interface ChipOption {
  value: string
  label: string
}

const { options, legend, disabled = false, invalid = false } = defineProps<{
  options: ChipOption[]
  /** Accessible name of the group. */
  legend?: string
  disabled?: boolean
  /** Red outline and aria-invalid; the rule itself ("at least one") belongs to the form. */
  invalid?: boolean
}>()

// Multiple choice; zero checked is allowed (UI 17 §6.2)
const model = defineModel<string[]>({ required: true })

// Reka appends in click order; the value follows the order of the options instead
function update(value: AcceptableValue | AcceptableValue[]): void {
  const checked = new Set(Array.isArray(value) ? value : [value])
  model.value = options.filter((option) => checked.has(option.value)).map((option) => option.value)
}
</script>

<template>
  <ToggleGroupRoot
    type="multiple"
    orientation="horizontal"
    :model-value="model"
    :disabled="disabled"
    :aria-label="legend"
    :aria-invalid="invalid || undefined"
    class="flex flex-wrap gap-2"
    @update:model-value="update"
  >
    <ToggleGroupItem
      v-for="option in options"
      :key="option.value"
      :value="option.value"
      :class="[
        'inline-flex h-10 min-w-16 items-center justify-center rounded-full border px-4 text-xs font-semibold uppercase outline-none transition-colors',
        'focus-visible:ring-4 focus-visible:ring-focus-ring motion-reduce:transition-none',
        'disabled:cursor-not-allowed disabled:opacity-60',
        model.includes(option.value)
          ? 'border-primary bg-primary-soft text-primary-hover'
          : ['bg-surface text-text-body enabled:hover:bg-surface-muted', invalid ? 'border-danger' : 'border-border'],
      ]"
    >
      {{ option.label }}
    </ToggleGroupItem>
  </ToggleGroupRoot>
</template>
