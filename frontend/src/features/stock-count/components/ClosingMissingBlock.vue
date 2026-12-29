<script setup lang="ts">
// "Sem medição no fechamento" (Stock-Count 32 §10.2): the items a closing left unmeasured. It is a notice
// only: it never blocks the validation (decision 145). The late count takes these items after it.
import { TriangleAlert } from '@lucide/vue'

import { BaseAlert } from '@/shared/components'

const { items = [] } = defineProps<{ items?: { id: string; name: string }[] }>()
</script>

<template>
  <BaseAlert v-if="items.length > 0" data-part="closing-missing" live tone="warning" :icon="TriangleAlert" title="Sem medição no fechamento">
    <p>Estes insumos ficaram sem medição. O ciclo fica incompleto até uma contagem tardia, depois de validar.</p>
    <ul class="mt-2 flex list-disc flex-col gap-0.5 pl-5">
      <li v-for="item in items" :key="item.id">{{ item.name }}</li>
    </ul>
  </BaseAlert>
</template>
