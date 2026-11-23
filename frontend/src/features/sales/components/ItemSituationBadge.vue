<script setup lang="ts">
import { BaseBadge, type BadgeTone } from '@/shared/components'

import type { ItemSituation } from '../types'

const { situation, detail = null, postedTone = 'neutral' } = defineProps<{
  situation: ItemSituation
  /** "faltam 2,3 kg", "mínimo 2 L", "só havia lote vencido". */
  detail?: string | null
  /** BAIXADO: neutral in the review, success in the result (frames 653:327 and 654:2). */
  postedTone?: BadgeTone
}>()

const LABELS: Record<ItemSituation, string> = {
  posted: 'Baixado',
  shortfall: 'Divergência',
  only_expired: 'Divergência',
  below_minimum: 'Abaixo do mínimo',
}
const tone = (value: ItemSituation): BadgeTone =>
  value === 'posted' ? postedTone : value === 'below_minimum' ? 'amber' : 'danger'
</script>

<template>
  <div class="flex flex-col items-start gap-1">
    <BaseBadge :tone="tone(situation)" shape="pill" size="sm" uppercase dot data-part="situation">{{ LABELS[situation] }}</BaseBadge>
    <span v-if="detail" data-part="situation-detail" class="text-2xs text-text-muted">{{ detail }}</span>
  </div>
</template>
