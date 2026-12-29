<script setup lang="ts">
// The strip of the table (F01n-3, F02n; Stock-Count 32 §10.2), the same in the review and in the result (F07n). In the
// review, the labels not found are classified on their cards (decision 154); the result only counts the unread ones.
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
/** Amber while labels wait to be classified (review) or were not read (result); green once settled. */
const labels = computed(() => {
  if (review && notFound) {
    const done = notFound.discarded + notFound.unread
    if (notFound.total === 0) return { tone: 'success' as const, title: '0 etiquetas não encontradas', caption: 'Todas as etiquetas guardadas foram lidas.' }
    if (done < notFound.total) {
      return {
        tone: 'amber' as const,
        title: `${notFound.total} ${notFound.total === 1 ? 'etiqueta não encontrada' : 'etiquetas não encontradas'}`,
        caption: 'Classifique cada uma: descartada ou saída sem leitura.',
      }
    }
    return {
      tone: 'success' as const,
      title: `${notFound.total} ${notFound.total === 1 ? 'etiqueta classificada' : 'etiquetas classificadas'}`,
      caption: `Pendência concluída: ${joined(notFound.discarded, notFound.unread)}.`,
    }
  }
  if (review) return null
  return labelsMissing === 0
    ? { tone: 'success' as const, title: '0 etiquetas sem leitura', caption: 'Todas as etiquetas guardadas foram lidas.' }
    : {
        tone: 'amber' as const,
        title: `${labelsMissing} ${labelsMissing === 1 ? 'etiqueta sem leitura' : 'etiquetas sem leitura'}`,
        caption: 'Saem do estoque como saída sem leitura na validação.',
      }
})
</script>

<template>
  <!-- The same strip in the review and in the result, at the top of the table card, tinted by state: amber while
       there are labels to settle, green once they are (pending item 2c; the foot of the result is gone) -->
  <div data-part="table-insights" class="grid grid-cols-1 border-b border-divider sm:grid-cols-2">
    <div
      v-if="labels"
      data-part="labels-missing"
      :data-tone="labels.tone"
      :class="['flex items-center gap-3 px-5 py-4 text-sm', labels.tone === 'success' ? 'bg-success-soft' : 'bg-amber-soft']"
    >
      <component :is="labels.tone === 'success' ? CircleCheck : Tag" :class="['size-5 shrink-0', labels.tone === 'success' ? 'text-success-text' : 'text-amber']" aria-hidden="true" />
      <span class="flex flex-col">
        <span :class="['font-semibold', labels.tone === 'success' ? 'text-success-text' : 'text-amber']">{{ labels.title }}</span>
        <span :class="['text-xs', labels.tone === 'success' ? 'text-success-text' : 'text-amber']">{{ labels.caption }}</span>
      </span>
    </div>
    <div data-part="without-difference" class="flex items-center gap-3 bg-success-soft px-5 py-4 text-sm">
      <CircleCheck class="size-5 shrink-0 text-success-text" aria-hidden="true" />
      <span class="flex flex-col">
        <span class="font-semibold text-success-text">{{ itemsWithoutDifference }} de {{ itemsCounted }} insumos sem diferença</span>
        <span class="text-xs text-success-text">Iguais ao estoque atual.</span>
      </span>
    </div>
  </div>
</template>
