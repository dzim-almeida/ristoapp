<script setup lang="ts">
import { computed } from 'vue'

import { BaseButton, BaseDialog, BaseSkeleton } from '@/shared/components'

const { pendingCount, names, loading = false } = defineProps<{
  pendingCount: number
  /** The first pending items (GET items?status=pending&page_size=6): five are shown. */
  names: string[]
  loading?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ viewPending: [] }>()

const SHOWN = 5
const shown = computed(() => names.slice(0, SHOWN))
const more = computed(() => pendingCount - shown.value.length)
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
</script>

<template>
  <BaseDialog
    v-model:open="open"
    title="Há itens sem medição"
    description="Conte todos os itens ou peça ao administrador para excluir o que não puder ser contado."
  >
    <div class="flex flex-col gap-3">
      <p data-part="pending-count" class="text-sm font-semibold text-text">{{ plural(pendingCount, 'item pendente', 'itens pendentes') }}</p>
      <div v-if="loading" class="flex flex-col gap-2" aria-hidden="true">
        <BaseSkeleton v-for="n in 3" :key="n" width="w-2/3" height="h-4" />
      </div>
      <ul v-else class="flex flex-col divide-y divide-divider rounded-xl border border-border text-sm" data-part="pending-names">
        <li v-for="name in shown" :key="name" class="flex justify-between gap-3 px-3 py-2">
          <span class="text-text">{{ name }}</span>
          <span class="text-text-muted">Sem medição</span>
        </li>
      </ul>
      <p v-if="!loading && more > 0" data-part="pending-more" class="text-sm text-text-muted">e mais {{ plural(more, 'item', 'itens') }}</p>
    </div>
    <template #footer>
      <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
      <BaseButton @click="emit('viewPending')">Ver itens pendentes</BaseButton>
    </template>
  </BaseDialog>
</template>
