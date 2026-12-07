<script setup lang="ts">
// The foot of the table (F01n-3, F02n; Stock-Count 32 §10.2) and of the result (F07n). In the review,
// the labels not found are classified on their cards (decision 154); the result keeps its text for later.
import { CircleCheck, Tag } from '@lucide/vue'
import { computed } from 'vue'

const { labelsMissing, itemsWithoutDifference, itemsCounted, review = false, notFound = null } = defineProps<{
  labelsMissing: number
  itemsWithoutDifference: number
  itemsCounted: number
  /** The review: the labels not found, how many are classified and how (F01n-3, F02n). */
  review?: boolean
  notFound?: { total: number; discarded: number; unread: number } | null
}>()

const joined = (discarded: number, unread: number) =>
  [discarded > 0 ? `${discarded} descartada${discarded > 1 ? 's' : ''}` : null, unread > 0 ? `${unread} saída${unread > 1 ? 's' : ''} sem leitura` : null]
    .filter(Boolean)
    .join(' e ')
const reviewLabels = computed(() => {
  if (!review || !notFound) return null
  const done = notFound.discarded + notFound.unread
  if (notFound.total === 0) return { title: '0 etiquetas não encontradas', caption: 'Todas as etiquetas guardadas foram lidas.' }
  if (done < notFound.total) return { title: `${notFound.total} ${notFound.total === 1 ? 'etiqueta não encontrada' : 'etiquetas não encontradas'}`, caption: 'Classifique cada uma: descartada ou saída sem leitura.' }
  return {
    title: `${notFound.total} ${notFound.total === 1 ? 'etiqueta classificada' : 'etiquetas classificadas'}`,
    caption: `Pendência concluída: ${joined(notFound.discarded, notFound.unread)}.`,
  }
})
</script>

<template>
  <div data-part="table-insights" class="grid grid-cols-1 divide-y divide-divider border-t border-divider bg-surface-muted/40 sm:grid-cols-2 sm:divide-x sm:divide-y-0">
    <p v-if="reviewLabels" data-part="labels-missing" class="flex items-start gap-3 px-5 py-3 text-sm">
      <Tag class="mt-0.5 size-4 shrink-0 text-amber" aria-hidden="true" />
      <span class="flex flex-col">
        <span class="font-semibold text-text">{{ reviewLabels.title }}</span>
        <span class="text-xs text-text-muted">{{ reviewLabels.caption }}</span>
      </span>
    </p>
    <p v-else data-part="labels-missing" class="flex items-start gap-3 px-5 py-3 text-sm">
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
        <span class="text-xs text-text-muted">iguais ao estoque atual</span>
      </span>
    </p>
  </div>
</template>
