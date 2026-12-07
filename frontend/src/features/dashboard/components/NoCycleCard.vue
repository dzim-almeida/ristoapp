<script setup lang="ts">
// The state without a closed cycle (Dashboard 08 §7.8, frame S2): one card in place of the financial section
import { ChartColumn } from '@lucide/vue'

import { BaseEmptyState } from '@/shared/components'
</script>

<template>
  <BaseEmptyState
    :icon="ChartColumn"
    title="Ainda não há ciclo fechado"
    description="CMV, estoque no fim, compras e perdas aparecem depois da segunda contagem completa validada. O estoque de hoje já está abaixo."
  />
</template>
