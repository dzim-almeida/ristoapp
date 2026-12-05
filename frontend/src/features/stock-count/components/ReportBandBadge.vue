<script setup lang="ts">
// The band of the unexplained (G01; Stock-Count 21 §9.3): green up to 5%, amber up to 15%, red above.
import { Check, CircleX, TriangleAlert } from '@lucide/vue'

import { BaseBadge } from '@/shared/components'

import type { ReportBand } from '../schemas/report.schema'
import { percentText } from '../utils'

const { band, percent = null } = defineProps<{ band: ReportBand; percent?: string | null }>()

const TONES = { green: 'success', amber: 'amber', red: 'danger' } as const
const ICONS = { green: Check, amber: TriangleAlert, red: CircleX }
const NAMES = { green: 'até 5%', amber: 'até 15%', red: 'acima de 15%' }
</script>

<template>
  <BaseBadge data-part="band" :data-band="band" :tone="TONES[band]" :icon="ICONS[band]">
    <slot>{{ percent === null ? NAMES[band] : percentText(percent) }}</slot>
  </BaseBadge>
</template>
