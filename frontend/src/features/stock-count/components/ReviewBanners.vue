<script setup lang="ts">
// The bands of the review (F01b, F02; Stock-Count 19 §9.5): the pendings stop the validation; the
// warnings do not.
import { CircleCheck, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseButton } from '@/shared/components'

const { pendings, resolved, warnings } = defineProps<{
  pendings: number
  resolved: number
  warnings: number
}>()

const emit = defineEmits<{ pendings: []; warnings: [] }>()

const allResolved = computed(() => pendings > 0 && resolved === pendings)
const open = computed(() => pendings - resolved)
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
</script>

<template>
  <div v-if="pendings > 0 || warnings > 0" data-part="review-banners" class="grid grid-cols-1 gap-4 lg:grid-cols-2">
    <div
      v-if="pendings > 0"
      data-part="pendings-banner"
      :data-tone="allResolved ? 'success' : 'danger'"
      role="status"
      :class="[
        'flex items-center gap-3 rounded-2xl border px-4 py-3',
        allResolved ? 'border-success-border bg-success-soft text-success-text' : 'border-danger-border bg-danger-soft text-danger-text',
      ]"
    >
      <component :is="allResolved ? CircleCheck : TriangleAlert" class="size-5 shrink-0" aria-hidden="true" />
      <div class="min-w-0 flex-1">
        <p class="font-semibold">{{ allResolved ? 'Pendências resolvidas' : `${plural(open, 'pendência', 'pendências')} para resolver` }}</p>
        <p class="text-sm">{{ allResolved ? 'Falta só o atestado de compras.' : 'Sem resolver todas, não dá para validar.' }}</p>
      </div>
      <BaseButton :variant="allResolved ? 'secondary' : 'primary'" size="sm" @click="emit('pendings')">Ver detalhes</BaseButton>
    </div>
    <div v-if="warnings > 0" data-part="warnings-banner" role="status" class="flex items-center gap-3 rounded-2xl border border-amber-border bg-amber-soft px-4 py-3 text-amber">
      <TriangleAlert class="size-5 shrink-0" aria-hidden="true" />
      <div class="min-w-0 flex-1">
        <p class="font-semibold">{{ plural(warnings, 'aviso', 'avisos') }}</p>
        <p class="text-sm">Não impedem a validação.</p>
      </div>
      <BaseButton variant="secondary" size="sm" @click="emit('warnings')">Ver detalhes</BaseButton>
    </div>
  </div>
</template>
