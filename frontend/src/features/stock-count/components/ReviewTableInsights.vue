<script setup lang="ts">
// The foot of the table of the review (F01b; Stock-Count 19 §9.5): the labels not read and the items
// with no difference, from the summary.
import { CircleCheck, Tag } from '@lucide/vue'

const { labelsMissing, itemsWithoutDifference, itemsCounted } = defineProps<{
  labelsMissing: number
  itemsWithoutDifference: number
  itemsCounted: number
}>()
</script>

<template>
  <div data-part="table-insights" class="grid grid-cols-1 divide-y divide-divider border-t border-divider bg-surface-muted/40 sm:grid-cols-2 sm:divide-x sm:divide-y-0">
    <p data-part="labels-missing" class="flex items-start gap-3 px-5 py-3 text-sm">
      <Tag class="mt-0.5 size-4 shrink-0 text-amber" aria-hidden="true" />
      <span class="flex flex-col">
        <span
          ><span class="font-semibold text-text">{{ labelsMissing }} {{ labelsMissing === 1 ? 'etiqueta' : 'etiquetas' }}</span>
          <span class="text-text-muted"> sem leitura</span></span
        >
        <span class="text-xs text-text-muted">{{ labelsMissing === 0 ? 'todas as etiquetas guardadas foram lidas' : 'saem do estoque como saída sem leitura na validação' }}</span>
      </span>
    </p>
    <p data-part="without-difference" class="flex items-start gap-3 px-5 py-3 text-sm">
      <CircleCheck class="mt-0.5 size-4 shrink-0 text-success-text" aria-hidden="true" />
      <span class="flex flex-col">
        <span
          ><span class="font-semibold text-text">{{ itemsWithoutDifference }} de {{ itemsCounted }}</span>
          <span class="text-text-muted"> insumos sem diferença</span></span
        >
        <span class="text-xs text-text-muted">iguais ao esperado</span>
      </span>
    </p>
  </div>
</template>
