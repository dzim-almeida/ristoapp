<script setup lang="ts">
import { CircleAlert } from '@lucide/vue'

const { label, unit, hint, badge, look = 'auto', error } = defineProps<{
  /** "CUSTO DOS INSUMOS" */
  label: string
  /** Unit after the label, in its own spelling: "CUSTO POR kg" (Tech-spec 37 §6.4). */
  unit?: string
  /** Line under the value: "Soma dos insumos listados". */
  hint: string
  /** Small tag at the right of the label: "Auto", "1 porção". */
  badge?: string
  /** auto: a computed value on gray; input: a field on white; total: the consolidated cost (the
   * gray of the Figma, #F1F3F5, leaves its red value below AA: the app background and a stronger
   * border instead). */
  look?: 'auto' | 'input' | 'total'
  /** Message of the field of an input card. */
  error?: string
}>()

defineSlots<{ default(): unknown }>()
</script>

<template>
  <!-- One card of "Dados Financeiros da Ficha" (Figma 398:822, 398:842, 398:870) -->
  <div
    data-part="financial-card"
    :class="[
      'flex flex-col gap-1 rounded-lg border p-4',
      look === 'input' && 'border-border-strong bg-surface',
      look === 'auto' && 'border-border bg-app-background',
      look === 'total' && 'border-border-strong bg-app-background',
    ]"
  >
    <div class="flex min-h-6 items-center justify-between gap-2">
      <p class="text-2xs font-bold tracking-wide uppercase" :class="look === 'total' ? 'text-text' : 'text-text-body'">
        {{ label }} <span v-if="unit" data-part="unit" class="normal-case">{{ unit }}</span>
      </p>
      <span v-if="badge" class="shrink-0 rounded border border-border bg-surface px-1.5 py-0.5 text-2xs font-semibold text-text-muted">
        {{ badge }}
      </span>
    </div>
    <slot />
    <p v-if="error" data-part="error" class="flex items-start gap-1 text-xs text-danger">
      <CircleAlert class="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
      <span>{{ error }}</span>
    </p>
    <p class="text-2xs text-text-muted">{{ hint }}</p>
  </div>
</template>
