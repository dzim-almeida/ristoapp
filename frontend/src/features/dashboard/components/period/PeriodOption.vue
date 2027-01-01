<script setup lang="ts">
import type { Component } from 'vue'

const { title, note, selected = false, trailingIcon } = defineProps<{
  title: string
  note?: string
  selected?: boolean
  trailingIcon?: Component
}>()
</script>

<template>
  <button
    type="button"
    data-option
    :aria-pressed="selected"
    :class="[
      'flex w-full items-center gap-2.5 rounded-[10px] border px-3 py-1.5 text-left transition-colors motion-reduce:transition-none',
      'focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
      selected ? 'border-highlight-border bg-highlight' : 'border-transparent hover:bg-surface-muted',
    ]"
  >
    <span class="min-w-0 flex-1">
      <span data-text :class="['block text-sm leading-[18px] font-medium', selected ? 'text-brand' : 'text-text']">{{ title }}</span>
      <span v-if="note" data-text class="block text-xs text-text-muted">{{ note }}</span>
    </span>
    <component :is="trailingIcon" v-if="trailingIcon" class="size-4.5 shrink-0 text-text-body" aria-hidden="true" />
  </button>
</template>
