<script setup lang="ts">
// The band of a reversed count (F10; Stock-Count 20 §9.1).
import { Undo2 } from '@lucide/vue'

import { BaseAlert } from '@/shared/components'

defineProps<{ reason: string | null }>()
</script>

<template>
  <BaseAlert data-part="reversed-notice" tone="danger" :icon="Undo2" :title="reason ? `Contagem estornada: &quot;${reason}&quot;` : 'Contagem estornada'">
    O estoque voltou ao que era antes da validação. Esta contagem não é mais corte de CMV.
  </BaseAlert>
</template>
