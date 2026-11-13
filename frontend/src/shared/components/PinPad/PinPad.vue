<script setup lang="ts">
import { Delete } from '@lucide/vue'

const { disabled = false } = defineProps<{ disabled?: boolean }>()

const emit = defineEmits<{ digit: [digit: string]; clear: []; backspace: [] }>()

const DIGITS = ['1', '2', '3', '4', '5', '6', '7', '8', '9'] as const

const key =
  'flex h-16 items-center justify-center rounded-xl border border-border bg-surface-muted text-2xl font-semibold text-text transition-colors hover:bg-surface-subtle focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none active:bg-surface-strong disabled:cursor-not-allowed disabled:opacity-50 sm:h-19'
</script>

<template>
  <div role="group" aria-label="Teclado numérico" class="grid grid-cols-3 gap-3">
    <button v-for="digit in DIGITS" :key="digit" type="button" :class="key" :disabled="disabled" @click="emit('digit', digit)">
      {{ digit }}
    </button>
    <button type="button" :class="[key, 'text-sm font-medium text-text-body']" :disabled="disabled" @click="emit('clear')">
      Limpar
    </button>
    <button type="button" :class="key" :disabled="disabled" @click="emit('digit', '0')">0</button>
    <button type="button" :class="key" aria-label="Apagar" :disabled="disabled" @click="emit('backspace')">
      <Delete class="size-6 text-text-body" aria-hidden="true" />
    </button>
  </div>
</template>
