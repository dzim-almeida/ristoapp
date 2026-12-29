<script setup lang="ts">
import { CircleAlert, Info } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseSkeleton } from '@/shared/components'

export interface PendingEntry {
  name: string
  /** A semi-prepared item is concluded by its labels or by "Não há etiquetas" (E04). */
  semi: boolean
}

const { pendingCount, items, loading = false, subject = 'count' } = defineProps<{
  /** What is short: one card (the items come from the refusal of the server) or a count without cards. */
  subject?: 'card' | 'count'
  pendingCount: number
  /** The first pending items (GET items?status=pending&page_size=6): five are shown. */
  items: PendingEntry[]
  loading?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ viewPending: [] }>()

const SHOWN = 5
const shown = computed(() => items.slice(0, SHOWN))
const more = computed(() => pendingCount - shown.value.length)
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="subject === 'card' ? 'Ainda há insumos sem medição neste cartão' : 'Ainda falta medir'"
    description="Conte todos os itens ou peça ao administrador para excluir o que não puder ser contado."
    :icon="CircleAlert"
  >
    <div class="flex flex-col gap-3">
      <p data-part="pending-count" class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ plural(pendingCount, 'pendência', 'pendências') }}</p>
      <div v-if="loading" class="flex flex-col gap-2" aria-hidden="true">
        <BaseSkeleton v-for="n in 3" :key="n" width="w-2/3" height="h-4" />
      </div>
      <ul v-else class="flex flex-col divide-y divide-divider rounded-xl border border-border text-sm" data-part="pending-names">
        <li v-for="item in shown" :key="item.name" class="flex justify-between gap-3 px-3 py-2">
          <span class="text-text">{{ item.name }}</span>
          <span class="text-xs font-medium text-amber">{{ item.semi ? 'Falta concluir' : 'Sem medição' }}</span>
        </li>
      </ul>
      <p v-if="!loading && more > 0" data-part="pending-more" class="text-sm text-text-muted">e mais {{ plural(more, 'item', 'itens') }}</p>
      <BaseAlert tone="neutral" :icon="Info">Etiqueta não encontrada não impede o envio: o administrador a classifica como "Descartada" ou "Saída sem leitura" na validação.</BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
      <BaseButton @click="emit('viewPending')">Ver itens pendentes</BaseButton>
    </template>
  </BaseDialog>
</template>
