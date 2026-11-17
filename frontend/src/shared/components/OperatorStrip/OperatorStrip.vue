<script setup lang="ts">
import { Users } from '@lucide/vue'

import BaseAvatar from '../BaseAvatar/BaseAvatar.vue'
import type { OperatorOption } from './types'

const { options, selectedLabel = 'selecionado' } = defineProps<{
  /** Up to three: the first of the LIFO order of the device. */
  options: OperatorOption[]
  /** Caption under the chosen name. */
  selectedLabel?: string
}>()

const model = defineModel<string | null>({ default: null })
const emit = defineEmits<{ more: [] }>()

defineSlots<{ empty?(): unknown }>()

function choose(option: OperatorOption): void {
  if (option.disabled) return
  model.value = option.id
}
</script>

<template>
  <div v-if="options.length === 0">
    <slot name="empty" />
  </div>
  <div v-else role="group" aria-label="Quem está fazendo" class="grid grid-cols-2 gap-3 sm:grid-cols-[repeat(3,minmax(0,1fr))_auto]">
    <button
      v-for="option in options.slice(0, 3)"
      :key="option.id"
      type="button"
      :aria-pressed="model === option.id"
      :aria-disabled="option.disabled || undefined"
      class="flex min-h-14 min-w-0 items-center gap-3 rounded-xl border bg-surface px-3 py-3 text-left transition-colors focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      :class="[
        model === option.id ? 'border-primary bg-highlight' : 'border-border hover:border-border-strong',
        option.disabled ? 'cursor-not-allowed opacity-50 hover:border-border' : '',
      ]"
      @click="choose(option)"
    >
      <BaseAvatar :name="option.name" size="sm" :tone="model === option.id ? 'brand' : 'neutral'" />
      <span class="flex min-w-0 flex-col">
        <span class="line-clamp-2 text-sm font-semibold break-words text-text">{{ option.name }}</span>
        <!-- Wraps instead of truncating: the countdown is the information ("bloqueado, 4:32") -->
        <span v-if="option.disabled && option.hint" class="text-xs leading-snug break-words text-text-muted">{{ option.hint }}</span>
        <span v-else-if="model === option.id" class="truncate text-xs font-medium text-primary">{{ selectedLabel }}</span>
      </span>
    </button>
    <button
      type="button"
      class="col-span-2 flex min-h-14 items-center justify-center gap-2 rounded-xl border border-dashed sm:px-4 border-border-strong bg-surface px-3 py-3 text-sm font-semibold text-text-body transition-colors hover:bg-surface-muted focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none sm:col-span-1"
      @click="emit('more')"
    >
      <Users class="size-4" aria-hidden="true" />
      Outros
    </button>
  </div>
</template>
