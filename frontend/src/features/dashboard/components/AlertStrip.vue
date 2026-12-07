<script setup lang="ts">
// "Pede ação hoje" (Dashboard 15, frames D1, S3, S5, R1 and R2): one strip, one line per alert, no
// strip at all without an alert. The links wait for the shortcuts step, as in the other sections.
import { BaseSkeleton } from '@/shared/components'

import { useAlertStrip } from '../composables/useAlertStrip'

const strip = useAlertStrip()
</script>

<template>
  <BaseSkeleton v-if="strip.loading.value" shape="block" height="h-12" />
  <section
    v-else-if="strip.alerts.value.length > 0 || strip.failed.value"
    aria-label="Pede ação hoje"
    class="flex flex-col gap-3 rounded-xl border border-amber-border bg-amber-soft px-4 py-2.5 md:flex-row md:items-center md:gap-4"
  >
    <p class="shrink-0 text-[13px] font-bold text-text">Pede ação hoje</p>
    <ul v-if="strip.alerts.value.length > 0" class="flex flex-col gap-2 text-[13px] font-semibold md:flex-row md:flex-wrap md:gap-x-5">
      <li v-for="alert in strip.alerts.value" :key="alert.key" class="flex items-center gap-2">
        <span class="size-2 rounded-full" :class="alert.tone === 'danger' ? 'bg-danger-text' : 'bg-amber'" aria-hidden="true" />
        <span :class="alert.tone === 'danger' ? 'text-danger-text' : 'text-text'">{{ alert.text }}</span>
      </li>
    </ul>
    <div v-if="strip.failed.value" class="flex flex-wrap items-center gap-3 text-sm">
      <span class="text-text-body">Não foi possível ver todos os avisos.</span>
      <button type="button" class="font-semibold text-danger-text underline disabled:opacity-60" :disabled="strip.retrying.value" @click="strip.retry">
        Tentar novamente
      </button>
    </div>
  </section>
</template>
