<script setup lang="ts">
// The "Principal" radio of the vendor line (Purchasing 02 §9.3, D2): a native radio, since shared/ has no
// BaseRadio and only shared/components may import reka-ui. The input is hidden but stays the focus target;
// the circle beside it carries the look of the frame.
const { name, checked, label } = defineProps<{
  /** Same name in every line: the browser makes them one group (arrow keys). */
  name: string
  checked: boolean
  /** "Principal" when marked, "Tornar principal" otherwise. */
  label: string
  disabled?: boolean
}>()

const emit = defineEmits<{ select: [] }>()
</script>

<template>
  <label class="inline-flex cursor-pointer items-center gap-2 text-sm text-text-body" :class="{ 'cursor-not-allowed opacity-60': disabled }">
    <input
      type="radio"
      class="peer sr-only"
      :name="name"
      :checked="checked"
      :disabled="disabled"
      @change="emit('select')"
    />
    <span
      aria-hidden="true"
      class="flex size-5 shrink-0 items-center justify-center rounded-full border-2 border-border-strong bg-surface transition-colors peer-checked:border-primary peer-focus-visible:ring-4 peer-focus-visible:ring-focus-ring"
      :class="checked ? 'after:size-2.5 after:rounded-full after:bg-primary' : ''"
    />
    <span :class="checked ? 'font-semibold text-text' : ''">{{ label }}</span>
  </label>
</template>
