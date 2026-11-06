<script setup lang="ts">
import { Check, CircleMinus, CircleX, Clock } from '@lucide/vue'
import { computed, type Component } from 'vue'

import { BaseBadge, type BadgeTone } from '@/shared/components'

import type { LotSituation } from '../types'

const { status } = defineProps<{ status: LotSituation }>()

// The same labels and tones as the lots page of Produções (no import between features)
const PRESENTATION: Record<LotSituation, { label: string; tone: BadgeTone; icon: Component }> = {
  valid: { label: 'Válido', tone: 'success', icon: Check },
  expiring: { label: 'Vence em breve', tone: 'amber', icon: Clock },
  expired: { label: 'Vencido', tone: 'danger', icon: CircleX },
  depleted: { label: 'Esgotado', tone: 'neutral', icon: CircleMinus },
}

const presentation = computed(() => PRESENTATION[status])
</script>

<template>
  <BaseBadge :tone="presentation.tone" :icon="presentation.icon" shape="pill" class="font-semibold whitespace-nowrap">
    {{ presentation.label }}
  </BaseBadge>
</template>
